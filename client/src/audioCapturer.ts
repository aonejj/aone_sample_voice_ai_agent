export interface IAudioCapturerListener {
  onCaptured(audioData: ArrayBuffer): void;
  onCaptureError(error: any): void;
}

export class AudioCapturer {
  private listener: IAudioCapturerListener;
  private stream: MediaStream | null = null;
    private audioContext: AudioContext | null = null;
    private source: MediaStreamAudioSourceNode | null = null;
    private worklet: AudioWorkletNode | null = null;

  constructor(listener: IAudioCapturerListener) {
    this.listener = listener;
  }

  async start() : Promise<boolean> {
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1 } });
      this.audioContext = new AudioContext({ sampleRate: 48000 });
        await this.audioContext.audioWorklet.addModule(
            "./dist/pcmProcessor.js"
        );

      this.source = this.audioContext.createMediaStreamSource(this.stream);

      this.worklet =
        new AudioWorkletNode(
            this.audioContext,
            "pcm-processor"
        );

      this.worklet.port.onmessage = (event) => {
        this.listener.onCaptured(event.data)
      };

      this.source.connect(this.worklet);
      return true;
    } catch (error) {
      this.listener.onCaptureError(error);
      return false;
    }
  }

  async stop() : Promise<void> {

    this.worklet?.disconnect();
    this.source?.disconnect();

    if (this.stream) {
        this.stream.getTracks().forEach(track => {
            track.stop();
        });
    }

    await this.audioContext?.close();

    this.worklet = null;
    this.source = null;
    this.stream = null;
    this.audioContext = null;
  }  
}