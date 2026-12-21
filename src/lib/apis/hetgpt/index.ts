import { WEBUI_API_BASE_URL } from '$lib/constants';

export type HetgptDocumentItem = {
	id: string;
	filename: string;
	extension: string;
	size?: number | null;
	content_type?: string | null;
	created_at?: number | null;
	updated_at?: number | null;
};

export type HetgptStudySession = {
	id: string;
	user_id: string;
	mode: 'mcq' | 'flashcards' | 'explain' | 'practice' | 'notes';
	language: 'en' | 'gu' | 'hi';
	difficulty: 'beginner' | 'advanced';
	source_type: 'topic' | 'file';
	source_id?: string | null;
	title: string;
	model_id?: string | null;
	content: Record<string, unknown>;
	progress: Record<string, unknown>;
	score?: number | null;
	total_questions?: number | null;
	created_at: number;
	updated_at: number;
};

export type HetgptStudyStats = {
	total_sessions: number;
	completed_quizzes: number;
	average_accuracy: number | null;
	mastered_cards: number;
	revision_items: number;
};

const jsonHeaders = (token: string) => ({
	Accept: 'application/json',
	'Content-Type': 'application/json',
	...(token ? { Authorization: `Bearer ${token}` } : {})
});

const parseResponse = async (res: Response) => {
	const data = await res.json().catch(() => null);
	if (!res.ok) {
		throw data?.detail ?? data?.message ?? `Request failed (${res.status})`;
	}
	return data;
};

export const getHetgptHealth = async (token: string = '') => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/health`, {
		method: 'GET',
		headers: jsonHeaders(token)
	});
	return parseResponse(res);
};

export const listHetgptDocuments = async (
	token: string
): Promise<{ items: HetgptDocumentItem[]; total: number }> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/documents/list`, {
		method: 'GET',
		headers: jsonHeaders(token)
	});
	return parseResponse(res);
};

export const analyzeHetgptDocument = async (
	token: string,
	payload: {
		file_id: string;
		task: 'summary' | 'key_points' | 'study_notes' | 'terminology' | 'qa';
		question?: string;
		language: 'en' | 'gu' | 'hi';
		model_id?: string;
	}
): Promise<{
	file_id: string;
	filename: string;
	task: string;
	language: string;
	model_id: string;
	result: string;
	sources: Array<{ section: string; excerpt: string }>;
	truncated: boolean;
}> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/documents/analyze`, {
		method: 'POST',
		headers: jsonHeaders(token),
		body: JSON.stringify(payload)
	});
	return parseResponse(res);
};

export const analyzeHetgptConversation = async (
	token: string,
	payload: {
		chat_id: string;
		mode: 'summary' | 'action_items';
		language?: 'auto' | 'en' | 'gu' | 'hi';
		model_id?: string;
	}
): Promise<{
	chat_id: string;
	title: string;
	mode: string;
	language: string;
	model_id: string;
	result: string;
}> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/conversation/analyze`, {
		method: 'POST',
		headers: jsonHeaders(token),
		body: JSON.stringify(payload)
	});
	return parseResponse(res);
};

export const generateHetgptStudy = async (
	token: string,
	payload: {
		mode: 'mcq' | 'flashcards' | 'explain' | 'practice' | 'notes';
		language: 'en' | 'gu' | 'hi';
		difficulty: 'beginner' | 'advanced';
		source_type: 'topic' | 'file';
		source_id?: string;
		topic?: string;
		count?: number;
		model_id?: string;
	}
): Promise<HetgptStudySession> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/study/generate`, {
		method: 'POST',
		headers: jsonHeaders(token),
		body: JSON.stringify(payload)
	});
	return parseResponse(res);
};

export const listHetgptStudySessions = async (
	token: string
): Promise<{ items: HetgptStudySession[]; stats: HetgptStudyStats }> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/study/sessions`, {
		method: 'GET',
		headers: jsonHeaders(token)
	});
	return parseResponse(res);
};

export const getHetgptStudySession = async (
	token: string,
	sessionId: string
): Promise<HetgptStudySession> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/study/sessions/${sessionId}`, {
		method: 'GET',
		headers: jsonHeaders(token)
	});
	return parseResponse(res);
};

export const updateHetgptStudyProgress = async (
	token: string,
	sessionId: string,
	payload: {
		progress: Record<string, unknown>;
		score?: number | null;
		total_questions?: number | null;
	}
): Promise<HetgptStudySession> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/study/sessions/${sessionId}/progress`, {
		method: 'POST',
		headers: jsonHeaders(token),
		body: JSON.stringify(payload)
	});
	return parseResponse(res);
};

export const deleteHetgptStudySession = async (
	token: string,
	sessionId: string
): Promise<boolean> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/study/sessions/${sessionId}`, {
		method: 'DELETE',
		headers: jsonHeaders(token)
	});
	return parseResponse(res);
};

export const recordComparisonPreference = async (
	token: string,
	payload: {
		chat_id: string;
		message_id: string;
		preferred_model_id: string;
		other_model_ids?: string[];
		reason?: string;
	}
): Promise<{ status: boolean; feedback_id?: string | null }> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/hetgpt/comparison/preference`, {
		method: 'POST',
		headers: jsonHeaders(token),
		body: JSON.stringify(payload)
	});
	return parseResponse(res);
};
