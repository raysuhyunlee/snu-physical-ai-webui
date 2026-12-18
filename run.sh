#!/bin/bash

image_name="big-data-univ"
container_name="big-data-univ"
host_port=3000
container_port=8080

docker build -t "$image_name" .
docker stop "$container_name" &>/dev/null || true
docker rm "$container_name" &>/dev/null || true

docker run -d -p "$host_port":"$container_port" \
    --add-host=host.docker.internal:host-gateway \
    -v "${image_name}:/app/backend/data" \
    -v /var/run/docker.sock:/var/run/docker.sock \
    --name "$container_name" \
    --restart always \
    "$image_name"

docker image prune -f
