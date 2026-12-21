export type MicrophonePermissionState = 'granted' | 'denied' | 'prompt' | 'unsupported' | 'unknown';

export type VoiceCapabilities = {
	hasGetUserMedia: boolean;
	hasMediaRecorder: boolean;
	hasSpeechRecognition: boolean;
	hasSpeechSynthesis: boolean;
};

const GUJARATI_RE = /[\u0A80-\u0AFF]/;
const DEVANAGARI_RE = /[\u0900-\u097F]/;

export function getVoiceCapabilities(): VoiceCapabilities {
	if (typeof window === 'undefined') {
		return {
			hasGetUserMedia: false,
			hasMediaRecorder: false,
			hasSpeechRecognition: false,
			hasSpeechSynthesis: false
		};
	}

	return {
		hasGetUserMedia: Boolean(navigator?.mediaDevices?.getUserMedia),
		hasMediaRecorder: typeof MediaRecorder !== 'undefined',
		hasSpeechRecognition: 'SpeechRecognition' in window || 'webkitSpeechRecognition' in window,
		hasSpeechSynthesis:
			'speechSynthesis' in window && typeof SpeechSynthesisUtterance !== 'undefined'
	};
}

export async function getMicrophonePermissionState(): Promise<MicrophonePermissionState> {
	if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
		return 'unsupported';
	}
	if (!navigator.permissions?.query) {
		return 'unknown';
	}
	try {
		const status = await navigator.permissions.query({ name: 'microphone' as PermissionName });
		if (status.state === 'granted' || status.state === 'denied' || status.state === 'prompt') {
			return status.state;
		}
		return 'unknown';
	} catch {
		return 'unknown';
	}
}

export async function requestMicrophoneAccess(): Promise<{
	granted: boolean;
	error?: string;
}> {
	if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
		return {
			granted: false,
			error: 'Microphone capture is not supported in this browser.'
		};
	}
	try {
		const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
		for (const track of stream.getTracks()) {
			track.stop();
		}
		return { granted: true };
	} catch (err: unknown) {
		const errObj = err as { name?: string; message?: string } | null;
		const name = errObj?.name || '';
		if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
			return {
				granted: false,
				error:
					'Microphone permission was denied. Allow microphone access in your browser site settings.'
			};
		}
		if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
			return {
				granted: false,
				error: 'No microphone device was found.'
			};
		}
		return {
			granted: false,
			error: errObj?.message || 'Unable to access microphone.'
		};
	}
}

export function normalizeSpeechLocale(code?: string | null): string {
	const raw = (code ?? '').trim().replace('_', '-');
	if (!raw) return '';
	const lower = raw.toLowerCase();
	if (lower === 'gu' || lower === 'gu-in') return 'gu-IN';
	if (lower === 'hi' || lower === 'hi-in') return 'hi-IN';
	if (lower === 'en') return 'en-US';
	return raw;
}

export function getSpeechRecognitionLang(
	preferredLang?: string | null,
	uiLanguage?: string | null
): string {
	const explicit = normalizeSpeechLocale(preferredLang);
	if (explicit) return explicit;
	const ui = normalizeSpeechLocale(uiLanguage);
	return ui || 'en-US';
}

export function detectTextSpeechLang(text: string): 'gu-IN' | 'hi-IN' | null {
	if (!text) return null;
	if (GUJARATI_RE.test(text)) return 'gu-IN';
	if (DEVANAGARI_RE.test(text)) return 'hi-IN';
	return null;
}

export function pickBestTTSVoice(
	voices: SpeechSynthesisVoice[],
	preferredVoiceURI?: string | null,
	preferredLang?: string | null
): SpeechSynthesisVoice | undefined {
	if (!voices?.length) return undefined;
	if (preferredVoiceURI) {
		const exact = voices.find((v) => v.voiceURI === preferredVoiceURI);
		if (exact) return exact;
	}
	const lang = normalizeSpeechLocale(preferredLang);
	if (lang) {
		const lower = lang.toLowerCase();
		const base = lower.split('-')[0];
		return (
			voices.find((v) => v.lang?.toLowerCase() === lower) ??
			voices.find((v) => v.lang?.toLowerCase().startsWith(`${base}-`)) ??
			voices.find((v) => v.lang?.toLowerCase() === base)
		);
	}
	return undefined;
}
