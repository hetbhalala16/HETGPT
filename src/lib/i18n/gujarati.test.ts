import { describe, expect, it } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';

describe('HETGPT Gujarati & Hindi localization completeness', () => {
	const localesRoot = path.resolve('src/lib/i18n/locales');

	it('registers Gujarati (gu-IN) and Hindi (hi-IN) in languages.json', () => {
		const languages = JSON.parse(fs.readFileSync(path.join(localesRoot, 'languages.json'), 'utf8'));
		const codes = languages.map((entry: { code: string }) => entry.code);
		expect(codes).toContain('gu-IN');
		expect(codes).toContain('hi-IN');
		expect(codes).toContain('en-US');
	});

	it('validates Gujarati and Hindi translation JSON catalogs contain non-empty translations', () => {
		const gu = JSON.parse(
			fs.readFileSync(path.join(localesRoot, 'gu-IN/translation.json'), 'utf8')
		);
		const hi = JSON.parse(
			fs.readFileSync(path.join(localesRoot, 'hi-IN/translation.json'), 'utf8')
		);

		expect(gu['Study Mode']).toBeTruthy();
		expect(gu['AI Document Intelligence']).toBeTruthy();
		expect(gu['Smart Prompt Library']).toBeTruthy();
		expect(gu['Powered by HETGPT']).toBeTruthy();
		expect(/[\u0A80-\u0AFF]/.test(gu['Study Mode'])).toBe(true);

		expect(hi['Study Mode']).toBeTruthy();
		expect(hi['Powered by HETGPT']).toBeTruthy();
	});
});
