export class AudioPlayer {
  private _audio_ctx: AudioContext | null = null;
  private _next_play_time: number = 0;
  private readonly _sample_rate: number = 48000;
  private _is_playing_session: boolean = false;


  private readonly _jitter_buffer_delay_sec: number = 0.15; 

  private readonly AUDIO_HARDWARE_BUFFER_MS = 800; // 하드웨어 출력 레이턴시 반영

  constructor(sampleRate: number = 48000) {
    this._sample_rate = sampleRate;
  }

  public create(audioCtx?: AudioContext): void {
    if (!this._audio_ctx) {
      this._audio_ctx = audioCtx || new (window.AudioContext || (window as any).webkitAudioContext)();
    }
    if (this._audio_ctx.state === "suspended") {
      this._audio_ctx.resume();
    }
    console.log("[AudioPlayer] AudioContext created.");
  }

  public start(): void {
    if (!this._audio_ctx) return;
    
    this._next_play_time = this._audio_ctx.currentTime + this._jitter_buffer_delay_sec;
    this._is_playing_session = true;
    
    console.log(`[AudioPlayer] Jitter buffer initialized. Session will start at ${this._next_play_time}s (Delay: ${this._jitter_buffer_delay_sec * 1000}ms)`);
  }

  public pushPcm(pcmData: ArrayBuffer): void {
    if (!this._is_playing_session || !this._audio_ctx) return;

    const int16Array = new Int16Array(pcmData);
    const samplesCount = int16Array.length;
    if (samplesCount === 0) return;

    const audioBuffer = this._audio_ctx.createBuffer(1, samplesCount, this._sample_rate);
    const channelData = audioBuffer.getChannelData(0);

    for (let i = 0; i < samplesCount; i++) {
      const sample = int16Array[i] as number;
      channelData[i] = sample < 0 ? sample / 32768.0 : sample / 32767.0;
    }

    const bufferSource = this._audio_ctx.createBufferSource();
    bufferSource.buffer = audioBuffer;
    bufferSource.connect(this._audio_ctx.destination);

    const currentTime = this._audio_ctx.currentTime;
    
    if (this._next_play_time < currentTime) {
      console.warn(`[AudioPlayer] Buffer underflow detected by jitter! Resetting timeline.`);
      this._next_play_time = currentTime + this._jitter_buffer_delay_sec;
    }

    bufferSource.start(this._next_play_time);
    
    this._next_play_time += audioBuffer.duration;
  }

  public isPlaybackCompleted(): boolean {
    if (!this._audio_ctx || !this._is_playing_session) return true;
  
    const bufferSec = this.AUDIO_HARDWARE_BUFFER_MS / 1000;
    return this._audio_ctx.currentTime >= this._next_play_time + bufferSec;
  }  

  public stop(): void {
    this._is_playing_session = false;
    this._next_play_time = 0;
    console.log("[AudioPlayer] Session stopped & Jitter buffer flushed.");
  }

  public close(): void {
    this.stop();
    if (this._audio_ctx) {
      this._audio_ctx.close();
      this._audio_ctx = null;
    }
  }
}