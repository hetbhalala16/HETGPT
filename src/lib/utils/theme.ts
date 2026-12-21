import { theme } from '$lib/stores';

type Mode = 'light' | 'dark';
export type ThemeColors = Partial<Record<Mode, { bg: string; fg: string }>>;
export type ChatDensity = 'compact' | 'comfortable' | 'spacious';

export type HetgptThemePreset = {
	id: string;
	name: string;
	description: string;
	mode: 'system' | 'dark' | 'light';
	colors: ThemeColors;
	accent: string;
	accentSecondary: string;
};

export const HETGPT_THEME_PRESETS: HetgptThemePreset[] = [
	{
		id: 'hetgpt-midnight',
		name: 'HETGPT Midnight Indigo',
		description: 'Deep navy-indigo dark surface with crisp electric cyan contrast.',
		mode: 'dark',
		colors: {
			dark: { bg: '#0b1020', fg: '#f8fafc' },
			light: { bg: '#f8fafc', fg: '#0f172a' }
		},
		accent: '#6366f1',
		accentSecondary: '#22d3ee'
	},
	{
		id: 'hetgpt-obsidian',
		name: 'HETGPT Obsidian Dark',
		description: 'Ultra-clean dark studio palette optimized for long focus sessions.',
		mode: 'dark',
		colors: {
			dark: { bg: '#090b10', fg: '#f1f5f9' },
			light: { bg: '#ffffff', fg: '#0f172a' }
		},
		accent: '#4f46e5',
		accentSecondary: '#06b6d4'
	},
	{
		id: 'hetgpt-daylight',
		name: 'HETGPT Daylight Crisp',
		description: 'Bright airy workspace with subtle slate surfaces and indigo accents.',
		mode: 'light',
		colors: {
			light: { bg: '#f8fafc', fg: '#0f172a' },
			dark: { bg: '#0b1020', fg: '#f8fafc' }
		},
		accent: '#4f46e5',
		accentSecondary: '#0891b2'
	},
	{
		id: 'hetgpt-paper',
		name: 'HETGPT Warm Study',
		description: 'Gentle warm paper light theme designed for comfortable reading & study.',
		mode: 'light',
		colors: {
			light: { bg: '#faf9f5', fg: '#1e293b' },
			dark: { bg: '#111827', fg: '#f8fafc' }
		},
		accent: '#4338ca',
		accentSecondary: '#0e7490'
	},
	{
		id: 'hetgpt-system',
		name: 'System Adaptive',
		description: 'Follows your OS dark/light preference with HETGPT balanced neutrals.',
		mode: 'system',
		colors: {
			dark: { bg: '#0b1020', fg: '#f8fafc' },
			light: { bg: '#ffffff', fg: '#0f172a' }
		},
		accent: '#6366f1',
		accentSecondary: '#22d3ee'
	}
];

// What the default greys are mixed from (see `--app-bg` / `--app-fg` in tailwind.css).
export const DEFAULT_THEME_COLORS: Record<Mode, { bg: string; fg: string }> = {
	light: { bg: '#f8fafc', fg: '#0f172a' },
	dark: { bg: '#0b1020', fg: '#f8fafc' }
};

export function getThemeColors(): ThemeColors {
	try {
		return JSON.parse(localStorage.themeColors ?? '{}');
	} catch {
		return {};
	}
}

export function setThemeColors(colors: ThemeColors): void {
	if (colors.light || colors.dark) localStorage.themeColors = JSON.stringify(colors);
	else localStorage.removeItem('themeColors');
	applyThemeColors();
}

export function applyChatDensity(density?: string | null): void {
	if (typeof document === 'undefined') return;
	const valid: ChatDensity =
		density === 'compact' || density === 'spacious' ? density : 'comfortable';
	document.documentElement.dataset.chatDensity = valid;
}

export function applyThemePreset(presetId: string): HetgptThemePreset | null {
	const preset = HETGPT_THEME_PRESETS.find((item) => item.id === presetId);
	if (!preset) return null;
	if (typeof localStorage !== 'undefined') {
		localStorage.setItem('hetgptThemePreset', preset.id);
	}
	setThemeColors(preset.colors);
	setTheme(preset.mode);
	if (typeof document !== 'undefined') {
		document.documentElement.style.setProperty('--hetgpt-accent', preset.accent);
		document.documentElement.style.setProperty('--hetgpt-accent-cyan', preset.accentSecondary);
	}
	return preset;
}

export function getActiveThemePresetId(): string {
	if (typeof localStorage === 'undefined') return 'hetgpt-midnight';
	return localStorage.getItem('hetgptThemePreset') || 'hetgpt-midnight';
}

let fixedElementFrame = 0;

// Keep in sync with the copy in app.html, which runs before first paint.
export function applyThemeColors(): void {
	const root = document.documentElement;
	const mode: Mode = root.classList.contains('dark') ? 'dark' : 'light';
	const colors = getThemeColors()[mode] ?? DEFAULT_THEME_COLORS[mode];
	if (colors) {
		root.style.setProperty('--app-bg', colors.bg);
		root.style.setProperty('--app-fg', colors.fg);
		document.querySelector('meta[name="theme-color"]')?.setAttribute('content', colors.bg);
	} else {
		root.style.removeProperty('--app-bg');
		root.style.removeProperty('--app-fg');
	}

	cancelAnimationFrame(fixedElementFrame);
	fixedElementFrame = requestAnimationFrame(() => {
		for (const edge of ['top', 'bottom']) {
			const fixedElement = document.createElement('div');
			fixedElement.style.cssText = `position: fixed; ${edge}: 0; left: 0; right: 0; height: 16px; z-index: 2147483647; background: ${getComputedStyle(document.body).backgroundColor};`;
			document.body.appendChild(fixedElement);
			requestAnimationFrame(() => requestAnimationFrame(() => fixedElement.remove()));
		}
	});
}

export function setTheme(value: string): void {
	localStorage.setItem('theme', value);
	theme.set(value);
	const dark =
		value === 'system'
			? window.matchMedia('(prefers-color-scheme: dark)').matches
			: value === 'dark';
	const root = document.documentElement;
	root.classList.remove(dark ? 'light' : 'dark');
	root.classList.add(dark ? 'dark' : 'light');
	const colors = getThemeColors()[dark ? 'dark' : 'light'] ?? DEFAULT_THEME_COLORS[dark ? 'dark' : 'light'];
	document
		.querySelector('meta[name="theme-color"]')
		?.setAttribute('content', colors.bg);
	applyThemeColors();
	window.applyTheme?.();
}
