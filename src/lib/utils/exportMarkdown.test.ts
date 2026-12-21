import { describe, expect, it } from 'vitest';
import { buildMarkdownFilename, formatChatAsMarkdown } from './exportMarkdown';

describe('HETGPT Markdown export utilities', () => {
	it('formats ordered chat history into readable Markdown with model attribution', () => {
		const md = formatChatAsMarkdown({
			chat: {
				title: 'Gujarati Study Notes',
				models: ['llama3.2'],
				history: {
					currentId: 'm2',
					messages: {
						m1: { role: 'user', content: 'Explain photosynthesis briefly.', parentId: null },
						m2: {
							role: 'assistant',
							model: 'llama3.2',
							content:
								'<details type="reasoning">internal</details>Photosynthesis converts light into energy.',
							parentId: 'm1'
						}
					}
				}
			}
		});

		expect(md).toContain('# Gujarati Study Notes');
		expect(md).toContain('- **Exported from:** HETGPT');
		expect(md).toContain('## User');
		expect(md).toContain('Explain photosynthesis briefly.');
		expect(md).toContain('## Assistant (llama3.2)');
		expect(md).toContain('Photosynthesis converts light into energy.');
		expect(md).not.toContain('<details');
	});

	it('sanitizes invalid filename characters when generating .md filenames', () => {
		expect(buildMarkdownFilename('Physics / Chapter 1: Notes?')).toBe(
			'chat-Physics-Chapter-1-Notes.md'
		);
		expect(buildMarkdownFilename('')).toBe('chat-hetgpt-chat.md');
	});
});
