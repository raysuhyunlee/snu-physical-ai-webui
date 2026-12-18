"""Per-user Open Terminal containers (auto-provisioned).

Each active user gets their own open-terminal Docker container named
"<name>-terminal", registered in `machines.connections` with a read grant for
that user only, and removed when the user is deleted.

All operations are best-effort: failures are logged and never break user
creation, activation or deletion.
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import secrets
import socket
import types
from urllib.parse import quote, urlparse

import httpx

from open_webui.models.config import Config

log = logging.getLogger(__name__)

DOCKER_SOCKET_PATH = os.getenv('DOCKER_SOCKET_PATH', '/var/run/docker.sock')
TERMINAL_CONTAINER_PORT = int(os.getenv('USER_TERMINAL_CONTAINER_PORT', '8000'))
TERMINAL_VOLUME_PATH = '/workspace'
CONNECTION_ID_PREFIX = 'user-terminal:'
LABEL_MANAGED = 'com.bigdatauniv.terminal.managed'
LABEL_OWNER = 'com.bigdatauniv.terminal.owner'
LABEL_USERNAME = 'com.bigdatauniv.terminal.username'
DEFAULT_IMAGE = 'ghcr.io/open-webui/open-terminal:latest'
DEFAULT_NAME_SUFFIX = '-terminal'
DEFAULT_FALLBACK_PORT = int(os.getenv('WEBUI_HOST_PORT', '58081'))
MAX_PORT_ATTEMPTS = 64
READY_TIMEOUT_SECONDS = float(os.getenv('USER_TERMINAL_READY_TIMEOUT', '45'))
READY_POLL_INTERVAL = 1.0


class DockerError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f'Docker API error {status}: {detail}')
        self.status = status
        self.detail = detail


class DockerEngine:
    """Minimal Docker Engine API client over the local unix socket."""

    def __init__(self, socket_path: str = DOCKER_SOCKET_PATH):
        self.socket_path = socket_path
        self._client: httpx.AsyncClient | None = None
        self._prefix = ''

    async def _client_ready(self) -> httpx.AsyncClient:
        if self._client is None:
            transport = httpx.AsyncHTTPTransport(uds=self.socket_path)
            client = httpx.AsyncClient(transport=transport, base_url='http://docker', timeout=60.0)
            try:
                resp = await client.get('/version')
                version = resp.json() if resp.status_code == 200 else {}
            except Exception as e:
                await client.aclose()
                raise DockerError(0, f'Docker socket unavailable: {e}')
            self._prefix = f"/v{(version or {}).get('ApiVersion') or '1.44'}"
            self._client = client
        return self._client

    async def request(self, method: str, path: str, **kwargs):
        client = await self._client_ready()
        resp = await client.request(method, f'{self._prefix}{path}', **kwargs)
        if resp.status_code >= 400:
            detail = resp.text
            try:
                detail = resp.json().get('message') or detail
            except Exception:
                pass
            raise DockerError(resp.status_code, detail)
        if resp.status_code == 204 or not resp.content:
            return None
        try:
            return resp.json()
        except Exception:
            return resp.text

    async def list_containers(self, all: bool = True):
        return await self.request('GET', '/containers/json', params={'all': '1' if all else '0'}) or []

    async def inspect_container(self, ref: str):
        return await self.request('GET', f'/containers/{quote(ref, safe="")}/json')

    async def create_container(self, name: str, payload: dict):
        return await self.request('POST', '/containers/create', params={'name': name}, json=payload)

    async def start_container(self, container_id: str):
        return await self.request('POST', f'/containers/{container_id}/start')

    async def remove_container(self, container_id: str, force: bool = True):
        params = {'force': '1', 'v': '1'} if force else {}
        return await self.request('DELETE', f'/containers/{container_id}', params=params)

    async def remove_volume(self, name: str):
        return await self.request('DELETE', f'/volumes/{quote(name, safe="")}')

    async def image_exists(self, image: str) -> bool:
        try:
            await self.request('GET', f'/images/{quote(image, safe="/:")}/json')
            return True
        except DockerError as e:
            if e.status == 404:
                return False
            raise

    async def close(self):
        if self._client is not None:
            await self._client.aclose()
            self._client = None


####################################
# Settings
####################################


async def _enabled() -> bool:
    try:
        return bool(await Config.get('user_terminals.enable', True))
    except Exception:
        return False


async def _image() -> str:
    try:
        return str(await Config.get('user_terminals.image', DEFAULT_IMAGE) or DEFAULT_IMAGE)
    except Exception:
        return DEFAULT_IMAGE


async def _name_suffix() -> str:
    try:
        return str(await Config.get('user_terminals.name_suffix', DEFAULT_NAME_SUFFIX) or DEFAULT_NAME_SUFFIX)
    except Exception:
        return DEFAULT_NAME_SUFFIX


####################################
# Ports
####################################


def _port_from_url(url: str) -> int | None:
    try:
        return urlparse(url).port
    except Exception:
        return None


async def _own_host_port(docker: DockerEngine) -> int:
    """The host port the Open WebUI container itself is published on."""
    app_port = os.getenv('PORT', '8080')
    try:
        info = await docker.inspect_container(socket.gethostname())
        bindings = ((info.get('NetworkSettings') or {}).get('Ports') or {}).get(f'{app_port}/tcp') or []
        if bindings and bindings[0].get('HostPort'):
            return int(bindings[0]['HostPort'])
    except Exception as e:
        log.debug('user-terminals: could not inspect own container: %s', e)
    return DEFAULT_FALLBACK_PORT


async def _base_port(docker: DockerEngine) -> int:
    configured = await Config.get('user_terminals.port_base', 0)
    try:
        configured = int(configured or 0)
    except (TypeError, ValueError):
        configured = 0
    if configured > 0:
        return configured
    return await _own_host_port(docker)


async def _used_host_ports(docker: DockerEngine) -> set[int]:
    used: set[int] = set()
    for container in await docker.list_containers(all=True):
        for port in container.get('Ports') or []:
            public = port.get('PublicPort')
            if public:
                used.add(int(public))
    for connection in await Config.get('machines.connections', []) or []:
        port = _port_from_url(connection.get('url') or '')
        if port:
            used.add(port)
    return used


####################################
# Naming / container payload
####################################


def _slug(text: str) -> str:
    return re.sub(r'[^a-z0-9_.-]+', '-', (text or '').strip().lower()).strip('-._')


def _name_base(user) -> str:
    candidates = [
        getattr(user, 'username', None),
        (getattr(user, 'email', '') or '').split('@')[0],
        getattr(user, 'name', None),
        f'user-{str(getattr(user, "id", ""))[:8]}',
    ]
    for candidate in candidates:
        slug = _slug(candidate or '')
        if slug:
            return slug[:60]
    return 'user'


def _container_name(user, suffix: str, taken: set[str]) -> str:
    base = _name_base(user)
    name = f'{base}{suffix}'
    if name in taken:
        name = f'{base}-{str(user.id)[:6]}{suffix}'
    return name


def _container_payload(user, name: str, image: str, api_key: str, port: int) -> dict:
    return {
        'Image': image,
        'Cmd': ['run'],
        'Env': [f'OPEN_TERMINAL_API_KEY={api_key}'],
        'ExposedPorts': {f'{TERMINAL_CONTAINER_PORT}/tcp': {}},
        'Labels': {
            LABEL_MANAGED: '1',
            LABEL_OWNER: str(user.id),
            LABEL_USERNAME: (getattr(user, 'username', None) or getattr(user, 'email', '') or '').lower()[:64],
        },
        'HostConfig': {
            'PortBindings': {
                f'{TERMINAL_CONTAINER_PORT}/tcp': [{'HostIp': '0.0.0.0', 'HostPort': str(port)}]
            },
            'Binds': [f'{name}-workspace:{TERMINAL_VOLUME_PATH}'],
            'RestartPolicy': {'Name': 'unless-stopped'},
        },
    }


####################################
# Container inspection helpers
####################################


def _container_api_key(info: dict) -> str:
    for env in ((info.get('Config') or {}).get('Env') or []):
        if env.startswith('OPEN_TERMINAL_API_KEY='):
            return env.split('=', 1)[1]
    return ''


def _container_host_port(info: dict) -> int | None:
    key = f'{TERMINAL_CONTAINER_PORT}/tcp'
    bindings = ((info.get('NetworkSettings') or {}).get('Ports') or {}).get(key)
    if not bindings:
        bindings = ((info.get('HostConfig') or {}).get('PortBindings') or {}).get(key)
    if bindings and bindings[0].get('HostPort'):
        return int(bindings[0]['HostPort'])
    return None


def _container_name_of(container: dict) -> str:
    names = container.get('Names') or []
    return names[0].lstrip('/') if names else ''


async def _find_owned_containers(docker: DockerEngine, user_id: str) -> list[dict]:
    containers = await docker.list_containers(all=True)
    return [c for c in containers if (c.get('Labels') or {}).get(LABEL_OWNER) == str(user_id)]


####################################
# Machine connections
####################################


def _connection_id(user_id: str) -> str:
    return f'{CONNECTION_ID_PREFIX}{user_id}'


def _build_connection(user, name: str, port: int, api_key: str) -> dict:
    return {
        'id': _connection_id(str(user.id)),
        'name': name,
        'enabled': True,
        'url': f'http://host.docker.internal:{port}',
        'path': '/openapi.json',
        'key': api_key,
        'auth_type': 'bearer',
        'config': {
            'enable': True,
            'access_grants': [
                {
                    'principal_type': 'user',
                    'principal_id': str(user.id),
                    'permission': 'read',
                }
            ],
        },
    }


async def _save_connection(entry: dict) -> bool:
    connections = await Config.get('machines.connections', []) or []
    others = [c for c in connections if c.get('id') != entry['id']]
    if len(others) == len(connections) and entry in connections:
        return False
    await Config.upsert({'machines.connections': [*others, entry]})
    return True


async def _remove_connection(user_id: str) -> bool:
    connections = await Config.get('machines.connections', []) or []
    filtered = [c for c in connections if c.get('id') != _connection_id(str(user_id))]
    if len(filtered) == len(connections):
        return False
    await Config.upsert({'machines.connections': filtered})
    return True


async def _refresh_machines(app=None, user_ids: list[str] | None = None) -> None:
    try:
        if app is None:
            from open_webui.main import app as app_instance

            app = app_instance
        from open_webui.utils.machines import notify_machines_changed
        from open_webui.utils.tools import set_machines

        await set_machines(types.SimpleNamespace(app=app))
        if user_ids:
            await notify_machines_changed(list(user_ids))
    except Exception as e:
        log.warning('user-terminals: failed to refresh machines: %s', e)


####################################
# Provisioning
####################################


async def _wait_ready(port: int, api_key: str) -> bool:
    url = f'http://host.docker.internal:{port}/api/config'
    headers = {'Authorization': f'Bearer {api_key}'} if api_key else {}
    loop = asyncio.get_event_loop()
    deadline = loop.time() + READY_TIMEOUT_SECONDS
    async with httpx.AsyncClient(timeout=5.0) as client:
        while True:
            try:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    return True
            except Exception:
                pass
            if loop.time() >= deadline:
                return False
            await asyncio.sleep(READY_POLL_INTERVAL)


async def _create_and_start(docker: DockerEngine, user, image: str, api_key: str):
    base = await _base_port(docker)
    used = await _used_host_ports(docker)
    taken = {_container_name_of(c) for c in await docker.list_containers(all=True)}
    name = _container_name(user, await _name_suffix(), taken)
    port = base
    for _ in range(MAX_PORT_ATTEMPTS):
        port += 1
        if port > 65535:
            break
        if port in used:
            continue
        payload = _container_payload(user, name, image, api_key, port)
        try:
            created = await docker.create_container(name, payload)
        except DockerError as e:
            if e.status == 409:
                name = f'{name}-{str(user.id)[:4]}'
                continue
            raise
        container_id = (created or {}).get('Id')
        if not container_id:
            raise DockerError(0, 'Docker did not return a container id')
        try:
            await docker.start_container(container_id)
        except DockerError as e:
            # Ports can still be taken (or reserved by the OS): try the next one.
            used.add(port)
            log.info('user-terminals: port %s unavailable for %s (%s)', port, name, e.detail)
            try:
                await docker.remove_container(container_id, force=True)
            except Exception:
                pass
            continue
        if not await _wait_ready(port, api_key):
            log.warning('user-terminals: container %s did not answer on port %s yet', name, port)
        return {'id': container_id, 'name': name, 'port': port}
    log.warning('user-terminals: no free port found for %s (base %s)', name, base)
    return None


async def _provision(docker: DockerEngine, user, *, app=None) -> bool:
    existing = await _find_owned_containers(docker, str(user.id))
    if existing:
        container = existing[0]
        name = _container_name_of(container)
        if container.get('State') != 'running':
            await docker.start_container(container['Id'])
        info = await docker.inspect_container(container['Id'])
        port = _container_host_port(info)
        api_key = _container_api_key(info)
        if not port:
            log.warning('user-terminals: existing container %s has no published port', name)
            return False
    else:
        image = await _image()
        if not await docker.image_exists(image):
            log.warning('user-terminals: image %s is not available locally; skipping terminal', image)
            return False
        api_key = secrets.token_urlsafe(24)
        created = await _create_and_start(docker, user, image, api_key)
        if not created:
            return False
        name, port = created['name'], created['port']

    changed = await _save_connection(_build_connection(user, name, port, api_key))
    if changed or not existing:
        await _refresh_machines(app=app, user_ids=[str(user.id)])
    return True


async def provision_user_terminal(user, *, app=None) -> bool:
    """Create (or repair) the user's terminal container and machine connection."""
    if user is None or getattr(user, 'role', 'pending') == 'pending':
        return False
    try:
        if not await _enabled():
            return False
        docker = DockerEngine()
        try:
            return await _provision(docker, user, app=app)
        finally:
            await docker.close()
    except Exception as e:
        log.warning('user-terminals: provisioning failed for user %s: %s', getattr(user, 'id', '?'), e)
        return False


####################################
# Removal
####################################


async def remove_user_terminal(user_id: str, *, app=None) -> bool:
    if not user_id:
        return False
    try:
        changed = False
        docker = DockerEngine()
        try:
            for container in await _find_owned_containers(docker, str(user_id)):
                name = _container_name_of(container)
                volumes = []
                try:
                    info = await docker.inspect_container(container['Id'])
                    volumes = [
                        mount['Name']
                        for mount in (info.get('Mounts') or [])
                        if mount.get('Type') == 'volume' and mount.get('Name')
                    ]
                except Exception:
                    pass
                await docker.remove_container(container['Id'], force=True)
                for volume in volumes or ([f'{name}-workspace'] if name else []):
                    try:
                        await docker.remove_volume(volume)
                    except DockerError as e:
                        log.debug('user-terminals: volume %s not removed: %s', volume, e)
                changed = True
        finally:
            await docker.close()

        if await _remove_connection(str(user_id)):
            changed = True
        if changed:
            await _refresh_machines(app=app, user_ids=[str(user_id)])
        return True
    except Exception as e:
        log.warning('user-terminals: removal failed for user %s: %s', user_id, e)
        return False


####################################
# Hooks (called from user lifecycle)
####################################


async def on_user_created(user) -> None:
    if user is not None and getattr(user, 'role', 'pending') != 'pending':
        await provision_user_terminal(user)


async def on_user_activated(user) -> None:
    if user is not None and getattr(user, 'role', 'pending') != 'pending':
        await provision_user_terminal(user)


async def on_user_deleted(user_id: str) -> None:
    await remove_user_terminal(str(user_id))


####################################
# Startup reconciliation
####################################


async def _all_users() -> list:
    from open_webui.models.users import Users

    users = []
    skip = 0
    while True:
        page = await Users.get_users(skip=skip, limit=200)
        batch = page.get('users', []) if isinstance(page, dict) else []
        if not batch:
            break
        users.extend(batch)
        skip += len(batch)
        if skip >= (page.get('total') or 0):
            break
    return users


async def _remove_container_with_volumes(docker: DockerEngine, container: dict) -> None:
    name = _container_name_of(container)
    volumes = []
    try:
        info = await docker.inspect_container(container['Id'])
        volumes = [
            mount['Name']
            for mount in (info.get('Mounts') or [])
            if mount.get('Type') == 'volume' and mount.get('Name')
        ]
    except Exception:
        pass
    await docker.remove_container(container['Id'], force=True)
    for volume in volumes or ([f'{name}-workspace'] if name else []):
        try:
            await docker.remove_volume(volume)
        except DockerError:
            pass
    log.info('user-terminals: removed orphan container %s', name)


async def reconcile_user_terminals(app=None) -> None:
    """Backfill terminals for active users and prune orphans (best-effort)."""
    try:
        if not await _enabled():
            return
        users = await _all_users()
        existing_ids = {str(u.id) for u in users}

        docker = DockerEngine()
        try:
            containers = await docker.list_containers(all=True)
            for container in containers:
                labels = container.get('Labels') or {}
                if labels.get(LABEL_MANAGED) != '1':
                    continue
                owner = labels.get(LABEL_OWNER)
                if owner and owner not in existing_ids:
                    await _remove_container_with_volumes(docker, container)

            for connection in await Config.get('machines.connections', []) or []:
                conn_id = str(connection.get('id', ''))
                if conn_id.startswith(CONNECTION_ID_PREFIX):
                    owner = conn_id[len(CONNECTION_ID_PREFIX) :]
                    if owner not in existing_ids:
                        await _remove_connection(owner)

            for user in users:
                if getattr(user, 'role', 'pending') == 'pending':
                    continue
                if getattr(user, 'archived_at', None) is not None:
                    continue
                try:
                    await _provision(docker, user, app=app)
                except Exception as e:
                    log.warning('user-terminals: backfill failed for %s: %s', user.id, e)
        finally:
            await docker.close()
    except Exception as e:
        log.warning('user-terminals: reconciliation failed: %s', e)
