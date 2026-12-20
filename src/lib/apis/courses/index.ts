import { WEBUI_API_BASE_URL } from '$lib/constants';

const request = async (path: string, token: string, init: RequestInit = {}) => {
	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/courses${path}`, {
		...init,
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			...(token && { authorization: `Bearer ${token}` }),
			...(init.headers ?? {})
		}
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err?.detail ?? err;
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

export const getCourses = async (token: string = '') => request('/', token);

export const getCourseById = async (token: string, id: string) => request(`/${id}`, token);

export const createNewCourse = async (token: string, name: string) =>
	request('/create', token, { method: 'POST', body: JSON.stringify({ name }) });

export type CoursePromptSuggestion = {
	title?: string[] | null;
	content: string;
};

export const updateCourseById = async (
	token: string,
	id: string,
	form: {
		name: string;
		model_id?: string | null;
		prompt_suggestions?: CoursePromptSuggestion[] | null;
	}
) => request(`/${id}/update`, token, { method: 'POST', body: JSON.stringify(form) });

export const addFileToCourseById = async (token: string, id: string, fileId: string) =>
	request(`/${id}/file/add`, token, { method: 'POST', body: JSON.stringify({ file_id: fileId }) });

export const removeFileFromCourseById = async (token: string, id: string, fileId: string) =>
	request(`/${id}/file/remove`, token, { method: 'POST', body: JSON.stringify({ file_id: fileId }) });

export const deleteCourseById = async (token: string, id: string) =>
	request(`/${id}/delete`, token, { method: 'DELETE' });
