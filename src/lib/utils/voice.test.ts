import { describe, expect, it } from 'vitest';
import { detectTextSpeechLang, normalizeSpeechLocale } from './voice';

describe('HETGPT Voice AI locale utilities', () => {
	it('normalizes Gujarati, Hindi, and English locale codes cleanly', () => {
		expect(normalizeSpeechLocale('gu')).toBe('gu-IN');
		expect(normalizeSpeechLocale('gu_in')).toBe('gu-IN');
		expect(normalizeSpeechLocale('hi')).toBe('hi-IN');
		expect(normalizeSpeechLocale('en')).toBe('en-US');
	});

	it('detects Gujarati and Devanagari Unicode scripts accurately for TTS selection', () => {
		expect(detectTextSpeechLang('નમસ્તે, HETGPT ગુજરાતી મોડ')).toBe('gu-IN');
		expect(detectTextSpeechLang('नमस्ते, यह हिंदी परीक्षण है')).toBe('hi-IN');
		expect(detectTextSpeechLang('Hello from HETGPT Assistant')).toBe(null);
	});
});
