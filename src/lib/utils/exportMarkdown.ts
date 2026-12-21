export type ExportableMessage = {
	role?: string;
	model?: string;
	modelName?: string;
	timestamp?: number;
	content?: string;
	output?: unknown;
};

export type ExportableChatPayload = {
	chat?: {
		title?: string;
		models?: string[];
		timestamp?: number;
		messages?: ExportableMessage[];
		history?: {
			currentId?: string | null;
			messages?: Record<string, ExportableMessage & { parentId?: string | null }>;
		};
	};
};

const stripThinkingDetails = (text: string): string => {
	return text
		.replace(/<details\b[^>]*>[\s\S]*?<\/details>/gi, '')
		.replace(/\n{3,}/g, '\n\n')
		.trim();
};

const collectMessagesFromHistory = (chatObj: ExportableChatPayload): ExportableMessage[] => {
	const history = chatObj?.chat?.history;
	if (history?.currentId && history?.messages) {
		const ordered: ExportableMessage[] = [];
		const visited = new Set<string>();
		let currentId: string | null | undefined = history.currentId;
		while (currentId && history.messages[currentId] && !visited.has(currentId)) {
			visited.add(currentId);
			ordered.unshift(history.messages[currentId]);
			currentId = history.messages[currentId].parentId;
		}
		if (ordered.length > 0) return ordered;
	}
	return Array.isArray(chatObj?.chat?.messages) ? chatObj.chat.messages : [];
};

export const formatChatAsMarkdown = (
	chatObj: ExportableChatPayload,
	extractContent?: (message: ExportableMessage) => string
): string => {
	const title = (chatObj?.chat?.title || 'HETGPT Conversation').trim();
	const models = (chatObj?.chat?.models || []).filter(Boolean);
	const messages = collectMessagesFromHistory(chatObj);

	const headerLines = [
		`# ${title}`,
		'',
		`- **Exported from:** HETGPT`,
		...(models.length > 0 ? [`- **Models:** ${models.join(', ')}`] : []),
		`- **Messages:** ${messages.length}`,
		`- **Exported at:** ${new Date().toISOString()}`,
		'',
		'---',
		''
	];

	const bodyBlocks = messages
		.map((msg) => {
			const role = (msg.role || 'assistant').toLowerCase();
			const speaker =
				role === 'assistant'
					? `Assistant${msg.modelName || msg.model ? ` (${msg.modelName || msg.model})` : ''}`
					: role === 'user'
						? 'User'
						: role.charAt(0).toUpperCase() + role.slice(1);

			const rawContent = extractContent
				? extractContent(msg)
				: stripThinkingDetails(typeof msg.content === 'string' ? msg.content : '');

			return `## ${speaker}\n\n${rawContent || '_Empty message_'}`;
		})
		.join('\n\n---\n\n');

	return `${headerLines.join('\n')}${bodyBlocks}\n`;
};

export const buildMarkdownFilename = (title?: string | null): string => {
	const slug = (title || 'hetgpt-chat')
		.trim()
		.replace(/[\\/:*?"<>|]+/g, '-')
		.replace(/\s+/g, '-')
		.replace(/-+/g, '-')
		.replace(/^-|-$/g, '')
		.slice(0, 64);
	return `chat-${slug || 'hetgpt-chat'}.md`;
};

export const downloadChatAsMarkdown = (
	chatObj: ExportableChatPayload,
	extractContent?: (message: ExportableMessage) => string
): void => {
	const md = formatChatAsMarkdown(chatObj, extractContent);
	const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
	const url = URL.createObjectURL(blob);
	const a = document.createElement('a');
	a.href = url;
	a.download = buildMarkdownFilename(chatObj?.chat?.title);
	document.body.appendChild(a);
	a.click();
	a.remove();
	setTimeout(() => URL.revokeObjectURL(url), 1000);
};
