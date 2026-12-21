<script lang="ts">
	import { getAccessToken } from '$lib/stores/session';
	import { toast } from 'svelte-sonner';
	import { createEventDispatcher, onMount, onDestroy, getContext } from 'svelte';

	import { user, settings, config, visibleControls } from '$lib/stores';
	import { getVoices as _getVoices } from '$lib/apis/audio';

	import Switch from '$lib/components/common/Switch.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import UserSettingField from './UserSettingField.svelte';
	import UserSettingRow from './UserSettingRow.svelte';
	import SettingsSelect from '$lib/components/common/SettingsSelect.svelte';
	import UserSettingSection from './UserSettingSection.svelte';
	import {
		getMicrophonePermissionState,
		getVoiceCapabilities,
		requestMicrophoneAccess,
		type MicrophonePermissionState,
		type VoiceCapabilities
	} from '$lib/utils/voice';
	const dispatch = createEventDispatcher();

	const i18n = getContext('i18n');

	export let saveSettings: Function;

	// Audio
	let conversationMode = false;
	let speechAutoSend = false;
	let responseAutoPlayback = false;
	let nonLocalVoices = false;

	let STTEngine = '';
	let STTLanguage = '';

	let TTSEngine = '';
	let TTSEngineConfig = {};

	let TTSModel = null;
	let TTSModelProgress = null;
	let TTSModelLoading = false;

	let voices = [];
	let voice = '';
	let getVoicesLoop: ReturnType<typeof setInterval> | undefined;

	// Audio speed control
	let playbackRate = 1;
	let micPermission: MicrophonePermissionState = 'unknown';
	let voiceCaps: VoiceCapabilities = {
		hasGetUserMedia: false,
		hasMediaRecorder: false,
		hasSpeechRecognition: false,
		hasSpeechSynthesis: false
	};
	let checkingMic = false;
	const quickLanguages = [
		{ value: '', label: 'Auto (Follow UI Language)' },
		{ value: 'en-US', label: 'English (en-US)' },
		{ value: 'gu-IN', label: 'Gujarati — ગુજરાતી (gu-IN)' },
		{ value: 'hi-IN', label: 'Hindi — हिन्दी (hi-IN)' }
	];

	const refreshVoiceStatus = async () => {
		voiceCaps = getVoiceCapabilities();
		micPermission = await getMicrophonePermissionState();
	};

	const handleRequestMic = async () => {
		checkingMic = true;
		const res = await requestMicrophoneAccess();
		await refreshVoiceStatus();
		checkingMic = false;
		if (res.granted) {
			toast.success($i18n.t('Microphone access granted.'));
		} else if (res.error) {
			toast.error($i18n.t(res.error));
		}
	};
	const inputClass =
		'h-7 w-full rounded-lg border border-base-100/50 bg-base-50/40 px-2 text-xs text-base-700 outline-hidden transition-colors placeholder:text-base-300 focus:border-blue-400 dark:border-base-0/[0.04] dark:bg-base-0/[0.03] dark:text-base-300 dark:placeholder:text-base-700 dark:focus:border-blue-500';

	const getVoices = async () => {
		clearInterval(getVoicesLoop);
		if (TTSEngine === 'browser-kokoro') {
			if (!TTSModel) {
				await loadKokoro();
			}

			voices = Object.entries(TTSModel.voices).map(([key, value]) => {
				return {
					id: key,
					name: value.name,
					localService: false
				};
			});
		} else {
			if ($config.audio.tts.engine === '') {
				getVoicesLoop = setInterval(async () => {
					voices = await speechSynthesis.getVoices();

					// do your loop
					if (voices.length > 0) {
						clearInterval(getVoicesLoop);
					}
				}, 100);
			} else {
				const res = await _getVoices(getAccessToken()).catch((e) => {
					toast.error(`${e}`);
				});

				if (res) {
					console.log(res);
					voices = res.voices;
				}
			}
		}
	};

	const setResponseAutoPlayback = async (enabled: boolean) => {
		responseAutoPlayback = enabled;
		saveSettings({ responseAutoPlayback: responseAutoPlayback });
	};

	const setSpeechAutoSend = async (enabled: boolean) => {
		speechAutoSend = enabled;
		saveSettings({ speechAutoSend: speechAutoSend });
	};

	onMount(async () => {
		playbackRate = $settings.audio?.tts?.playbackRate ?? 1;
		conversationMode = $settings.conversationMode ?? false;
		speechAutoSend = $settings.speechAutoSend ?? false;
		responseAutoPlayback = $settings.responseAutoPlayback ?? false;

		STTEngine = $settings?.audio?.stt?.engine ?? '';
		STTLanguage = $settings?.audio?.stt?.language ?? '';

		TTSEngine = $settings?.audio?.tts?.engine ?? '';
		TTSEngineConfig = $settings?.audio?.tts?.engineConfig ?? {};

		if ($settings?.audio?.tts?.defaultVoice === $config.audio.tts.voice) {
			voice = $settings?.audio?.tts?.voice ?? $config.audio.tts.voice ?? '';
		} else {
			voice = $config.audio.tts.voice ?? '';
		}

		nonLocalVoices = $settings.audio?.tts?.nonLocalVoices ?? false;

		await getVoices();
		await refreshVoiceStatus();
	});

	onDestroy(() => clearInterval(getVoicesLoop));

	$: if (TTSEngine && TTSEngineConfig) {
		onTTSEngineChange();
	}

	const onTTSEngineChange = async () => {
		if (TTSEngine === 'browser-kokoro') {
			await loadKokoro();
		}
	};

	const loadKokoro = async () => {
		if (TTSEngine === 'browser-kokoro') {
			voices = [];

			if (TTSEngineConfig?.dtype) {
				TTSModel = null;
				TTSModelProgress = null;
				TTSModelLoading = true;

				const model_id = 'onnx-community/Kokoro-82M-v1.0-ONNX';

				const { KokoroTTS } = await import('kokoro-js');
				const adapter = await navigator?.gpu?.requestAdapter().catch(() => null);
				TTSModel = await KokoroTTS.from_pretrained(model_id, {
					dtype: TTSEngineConfig.dtype, // Options: "fp32", "fp16", "q8", "q4", "q4f16"
					device: adapter ? 'webgpu' : 'wasm', // Detect WebGPU
					progress_callback: (e) => {
						TTSModelProgress = e;
						console.log(e);
					}
				});

				await getVoices();

				// const blobUrl = URL.createObjectURL(await rawAudio.toBlob());
				// const audio = new Audio(blobUrl);

				// audio.play();
			}
		}
	};
</script>

<form
	id="tab-audio"
	class="flex flex-col h-full justify-between text-sm"
	on:submit|preventDefault={async () => {
		saveSettings({
			audio: {
				stt: {
					engine: STTEngine !== '' ? STTEngine : undefined,
					language: STTLanguage !== '' ? STTLanguage : undefined
				},
				tts: {
					engine: TTSEngine !== '' ? TTSEngine : undefined,
					engineConfig: TTSEngineConfig,
					playbackRate: playbackRate,
					voice: voice !== '' ? voice : undefined,
					defaultVoice: $config?.audio?.tts?.voice ?? '',
					nonLocalVoices: $config.audio.tts.engine === '' ? nonLocalVoices : undefined
				}
			}
		});
		dispatch('save');
	}}
>
	<div class="flex-1 min-h-0 overflow-y-auto scrollbar-hover pe-1.5">
		<UserSettingSection title={$i18n.t('Microphone & Browser Voice Capabilities')} first>
			<div class="rounded-xl border border-base-100 bg-base-50/60 p-3 text-xs dark:border-base-850 dark:bg-base-900/50">
				<div class="flex flex-wrap items-center justify-between gap-2">
					<div class="flex items-center gap-2">
						<span class="font-medium text-base-800 dark:text-base-100">
							{$i18n.t('Microphone permission')}:
						</span>
						<span
							class="rounded-full px-2 py-0.5 text-[0.6875rem] font-medium {micPermission === 'granted'
								? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300'
								: micPermission === 'denied'
									? 'bg-rose-500/15 text-rose-600 dark:text-rose-300'
									: 'bg-amber-500/15 text-amber-600 dark:text-amber-300'}"
						>
							{micPermission === 'granted'
								? $i18n.t('Allowed')
								: micPermission === 'denied'
									? $i18n.t('Blocked')
									: micPermission === 'unsupported'
										? $i18n.t('Unsupported')
										: $i18n.t('Ask on use')}
						</span>
					</div>

					<button
						type="button"
						disabled={checkingMic || !voiceCaps.hasGetUserMedia}
						class="rounded-lg border border-base-200 bg-base-0 px-2.5 py-1 text-[0.6875rem] font-medium text-base-700 transition hover:bg-base-100 disabled:opacity-50 dark:border-base-700 dark:bg-base-850 dark:text-base-200 dark:hover:bg-base-800"
						on:click={handleRequestMic}
					>
						{checkingMic ? $i18n.t('Checking...') : $i18n.t('Check Microphone Access')}
					</button>
				</div>

				<div class="mt-2.5 grid grid-cols-1 gap-1.5 sm:grid-cols-3 text-[0.6875rem] text-base-500 dark:text-base-400">
					<div>
						{$i18n.t('Audio Capture')}:
						<span class="font-medium text-base-700 dark:text-base-200">
							{voiceCaps.hasGetUserMedia && voiceCaps.hasMediaRecorder
								? $i18n.t('Supported')
								: $i18n.t('Unavailable')}
						</span>
					</div>
					<div>
						{$i18n.t('Web Speech Input')}:
						<span class="font-medium text-base-700 dark:text-base-200">
							{voiceCaps.hasSpeechRecognition ? $i18n.t('Supported') : $i18n.t('Unavailable')}
						</span>
					</div>
					<div>
						{$i18n.t('Browser Read Aloud')}:
						<span class="font-medium text-base-700 dark:text-base-200">
							{voiceCaps.hasSpeechSynthesis ? $i18n.t('Supported') : $i18n.t('Unavailable')}
						</span>
					</div>
				</div>

				{#if micPermission === 'denied'}
					<p class="mt-2 text-[0.6875rem] text-rose-600 dark:text-rose-400">
						{$i18n.t(
							'Microphone access is blocked by your browser. Click the site lock/settings icon in the address bar to allow microphone access.'
						)}
					</p>
				{/if}
			</div>
		</UserSettingSection>

		<UserSettingSection title={$i18n.t('settings.personal.audio.sections.sttSettings.title')}>
			{#if $config.audio.stt.engine !== 'web'}
				{#if $visibleControls['settings.speech_to_text_engine']}
					<UserSettingRow
						label={$i18n.t('settings.personal.audio.speechToTextEngine.label')}
						description={$i18n.t('settings.personal.audio.speechToTextEngine.description')}
						let:labelId
					>
						<SettingsSelect
							id={`${labelId}-control`}
							bind:value={STTEngine}
							placeholder={$i18n.t('Select an engine')}
						>
							<option value="">{$i18n.t('Default')}</option>
							<option value="web">{$i18n.t('Web API')}</option>
						</SettingsSelect>
					</UserSettingRow>
				{/if}

				<UserSettingRow
					label={$i18n.t('Quick Voice Language')}
					description={$i18n.t('Select English, Gujarati, or Hindi speech recognition.')}
					let:labelId
				>
					<SettingsSelect
						id={`${labelId}-preset`}
						value={quickLanguages.some((l) => l.value === STTLanguage) ? STTLanguage : ''}
						on:change={(e) => {
							STTLanguage = e.currentTarget.value;
						}}
					>
						{#each quickLanguages as preset}
							<option value={preset.value}>{$i18n.t(preset.label)}</option>
						{/each}
					</SettingsSelect>
				</UserSettingRow>

				<UserSettingRow
					label={$i18n.t('settings.personal.audio.language.label')}
					description={$i18n.t('settings.personal.audio.language.description')}
					let:labelId
				>
					<Tooltip
						content={$i18n.t(
							'The language of the input audio. Supplying the input language in ISO-639-1 (e.g. en) format will improve accuracy and latency. Leave blank to automatically detect the language.'
						)}
						placement="top"
					>
						<input
							id={`${labelId}-control`}
							type="text"
							bind:value={STTLanguage}
							aria-label={$i18n.t('Speech-to-Text Language')}
							placeholder={$i18n.t('e.g. en')}
							class="h-7 w-24 rounded-lg border border-base-100/50 bg-base-50/40 px-2 text-end text-xs text-base-700 outline-hidden transition-colors placeholder:text-base-300 focus:border-blue-400 dark:border-base-0/[0.04] dark:bg-base-0/[0.03] dark:text-base-300 dark:placeholder:text-base-700 dark:focus:border-blue-500"
						/>
					</Tooltip>
				</UserSettingRow>
			{/if}

			<UserSettingRow
				let:labelId
				label={$i18n.t('settings.personal.audio.instantAutoSendAfterVoiceTranscription.label')}
				description={$i18n.t(
					'settings.personal.audio.instantAutoSendAfterVoiceTranscription.description'
				)}
			>
				<Switch
					ariaLabelledbyId={labelId}
					state={speechAutoSend}
					ariaLabel={$i18n.t(
						'settings.personal.audio.instantAutoSendAfterVoiceTranscription.label'
					)}
					on:change={(event) => {
						setSpeechAutoSend(event.detail);
					}}
				/>
			</UserSettingRow>
		</UserSettingSection>

		<UserSettingSection title={$i18n.t('settings.personal.audio.sections.ttsSettings.title')}>
			{#if $visibleControls['settings.text_to_speech_engine']}
				<UserSettingRow
					label={$i18n.t('settings.personal.audio.textToSpeechEngine.label')}
					description={$i18n.t('settings.personal.audio.textToSpeechEngine.description')}
					let:labelId
				>
					<SettingsSelect
						id={`${labelId}-control`}
						bind:value={TTSEngine}
						placeholder={$i18n.t('Select an engine')}
					>
						<option value="">{$i18n.t('Default')}</option>
						<option value="browser-kokoro">{$i18n.t('Kokoro.js (Browser)')}</option>
					</SettingsSelect>
				</UserSettingRow>
			{/if}

			{#if TTSEngine === 'browser-kokoro'}
				<UserSettingRow
					label={$i18n.t('settings.personal.audio.kokoroJsDtype.label')}
					description={$i18n.t('settings.personal.audio.kokoroJsDtype.description')}
					let:labelId
				>
					<SettingsSelect
						id={`${labelId}-control`}
						bind:value={TTSEngineConfig.dtype}
						placeholder={$i18n.t('Select dtype')}
					>
						<option value="" disabled selected>{$i18n.t('Select dtype')}</option>
						<option value="fp32">fp32</option>
						<option value="fp16">fp16</option>
						<option value="q8">q8</option>
						<option value="q4">q4</option>
					</SettingsSelect>
				</UserSettingRow>
			{/if}

			<UserSettingRow
				let:labelId
				label={$i18n.t('settings.personal.audio.autoPlaybackResponse.label')}
				description={$i18n.t('settings.personal.audio.autoPlaybackResponse.description')}
			>
				<Switch
					ariaLabelledbyId={labelId}
					state={responseAutoPlayback}
					ariaLabel={$i18n.t('settings.personal.audio.autoPlaybackResponse.label')}
					on:change={(event) => {
						setResponseAutoPlayback(event.detail);
					}}
				/>
			</UserSettingRow>

			<UserSettingRow
				label={$i18n.t('settings.personal.audio.speechPlaybackSpeed.label')}
				description={$i18n.t('settings.personal.audio.speechPlaybackSpeed.description')}
				let:labelId
			>
				<div class="relative flex items-center gap-1.5 text-xs text-base-500 dark:text-base-400">
					<input
						id={`${labelId}-control`}
						type="number"
						min="0"
						step="0.01"
						bind:value={playbackRate}
						class="h-7 w-16 rounded-lg border border-base-100/50 bg-base-50/40 px-2 text-end text-xs text-base-700 outline-hidden transition-colors focus:border-blue-400 dark:border-base-0/[0.04] dark:bg-base-0/[0.03] dark:text-base-300 dark:focus:border-blue-500"
					/>
					x
				</div>
			</UserSettingRow>
		</UserSettingSection>

		{#if TTSEngine === 'browser-kokoro'}
			{#if TTSModel}
				<UserSettingSection title={$i18n.t('settings.personal.audio.sections.voice.title')}>
					<UserSettingField
						label={$i18n.t('settings.personal.audio.kokoroVoice.label')}
						description={$i18n.t('settings.personal.audio.kokoroVoice.description')}
					>
						<input
							list="voice-list"
							class={inputClass}
							bind:value={voice}
							aria-label={$i18n.t('settings.personal.audio.sections.voice.title')}
							placeholder={$i18n.t('Select a voice')}
						/>

						<datalist id="voice-list">
							{#each voices as voice}
								<option value={voice.id}>{voice.name}</option>
							{/each}
						</datalist>
					</UserSettingField>
				</UserSettingSection>
			{:else}
				<UserSettingSection title={$i18n.t('settings.personal.audio.sections.voice.title')}>
					<div class="flex items-center gap-2 text-xs text-base-800 dark:text-base-200">
						<Spinner className="size-4" />

						<div class="shimmer">
							{$i18n.t('Loading Kokoro.js...')}
							{TTSModelProgress && TTSModelProgress.status === 'progress'
								? `(${Math.round(TTSModelProgress.progress * 10) / 10}%)`
								: ''}
						</div>
					</div>

					<div class="text-[0.6875rem] text-base-500 dark:text-base-400">
						{$i18n.t('Please do not close the settings page while loading the model.')}
					</div>
				</UserSettingSection>
			{/if}
		{:else if $config.audio.tts.engine === ''}
			<UserSettingSection title={$i18n.t('settings.personal.audio.sections.voice.title')}>
				<UserSettingField
					label={$i18n.t('settings.personal.audio.browserVoice.label')}
					description={$i18n.t('settings.personal.audio.browserVoice.description')}
				>
					<SettingsSelect
						bind:value={voice}
						className="w-full"
						ariaLabel={$i18n.t('settings.personal.audio.sections.voice.title')}
					>
						<option value="" selected={voice !== ''}>{$i18n.t('Default')}</option>
						{#each voices.filter((v) => nonLocalVoices || v.localService === true) as _voice}
							<option
								value={_voice.voiceURI}
								class="bg-base-100 dark:bg-base-700"
								selected={voice === _voice.voiceURI}>{_voice.name}</option
							>
						{/each}
					</SettingsSelect>
				</UserSettingField>
				<UserSettingRow
					let:labelId
					label={$i18n.t('settings.personal.audio.allowNonLocalVoices.label')}
					description={$i18n.t('settings.personal.audio.allowNonLocalVoices.description')}
				>
					<Switch ariaLabelledbyId={labelId} bind:state={nonLocalVoices} />
				</UserSettingRow>
			</UserSettingSection>
		{:else if $config.audio.tts.engine !== ''}
			<UserSettingSection title={$i18n.t('settings.personal.audio.sections.voice.title')}>
				<UserSettingField
					label={$i18n.t('settings.personal.audio.serviceVoice.label')}
					description={$i18n.t('settings.personal.audio.serviceVoice.description')}
				>
					<input
						list="voice-list"
						class={inputClass}
						bind:value={voice}
						aria-label={$i18n.t('settings.personal.audio.sections.voice.title')}
						placeholder={$i18n.t('Select a voice')}
					/>

					<datalist id="voice-list">
						{#each voices as voice}
							<option value={voice.id}>{voice.name}</option>
						{/each}
					</datalist>
				</UserSettingField>
			</UserSettingSection>
		{/if}
	</div>

	<div class="shrink-0 flex justify-end pt-3 text-sm font-normal">
		<button
			class="flex h-7 shrink-0 items-center justify-center gap-1.5 rounded-lg bg-base-900 px-2.5 text-xs font-normal text-base-0 transition hover:bg-base-1000 disabled:opacity-60 dark:bg-base-100 dark:text-base-900 dark:hover:bg-base-0"
			type="submit"
		>
			{$i18n.t('Save')}
		</button>
	</div>
</form>
