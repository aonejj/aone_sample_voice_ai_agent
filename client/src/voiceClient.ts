
import { WSClient, IWebsocketListener } from './webSocket.js';
import { IAudioCapturerListener, AudioCapturer } from './audioCapturer.js';
import { AudioPlayer } from './audioPlayer.js';

export interface IClientListener {
  onStatusChange(status: string): void;
  onUserTextMessage(text: string): void;
  onAITextMessage(text: string): void;
  onHistoryData(items: {role: string, content: string, created_at: number}[]): void;
}

export class Client implements IWebsocketListener, IAudioCapturerListener {
  private _ws_client: any;
  private _audio_capturer: any;
  private _audio_player: any;
  private readonly _url: string;
  private _listener: IClientListener | null = null;
  private _isCapturing: boolean = false;
  private _isUserSpeaking: boolean = false;
  private _is_first_ai_pcm: boolean = true;

  constructor(url: string, listener?: IClientListener) {
    console.log("Client constructor, url:", url);
    this._url = url;
    this._listener = listener || null;
  }

  Open() { 
    console.log("Client Open, url:", this._url);
    this._ws_client = new WSClient(this._url, this); 
  }

  Close() {
    if(this._ws_client) {
      this._ws_client.close();
    }
  }

  requestHistory() {
    this._ws_client?.send(JSON.stringify({ type: "get_history" }));
  }

  setModel(model: string) {
    this._ws_client?.send(JSON.stringify({ type: "set_model", model }));
  }  

  onOpen() {
    console.log("Client connected");
    this._listener?.onStatusChange("connected");
  }

  onClose() {
    console.log("Client disconnected");
    this.playerClose();
    this.capturerStop();
  }

  onMessage(message: string) {
    console.log("Client received message:", message);

    if (message.startsWith("{")) {
      try {
        const msg = JSON.parse(message);
        if (msg.type === "history") {
          this._listener?.onHistoryData(msg.data);
          return;
        }
      } catch (_) {}
    }    

    if (message.startsWith("$")) {
      const status = message.slice(1);

      if (status === "prepared") {
        this._listener?.onStatusChange(status);
        this.capturerCreate();
        this.playerCreate();
      } else if (status === "user speaking") {
        if (this._isCapturing === false) {
          this.capturerStart();
        }
        this.waitForPlaybackCompleteAndStartCapture();
      } else if (status === "ai speaking") {
        this._listener?.onStatusChange(status);
        this._isUserSpeaking = false;
        this._is_first_ai_pcm = true;
      }      
    } else if (message.startsWith("U:")) {
      const text = message.slice(2);
      this._listener?.onUserTextMessage(text);
    } else if (message.startsWith("A:")) {
      const text = message.slice(2);
      this._listener?.onAITextMessage(text);
    }
  }

  onPCM(pcmData: ArrayBuffer) {
    console.log("Client received PCM data ${pcmData.byteLength}");
    if(this._is_first_ai_pcm) {
      this._is_first_ai_pcm = false;
      this._audio_player.start();
    }

    this._audio_player.pushPcm(pcmData);
  }

  onError(error: any) {
    console.error("Client error:", error);
    this._listener?.onStatusChange("error");
    this.playerClose();
    this.capturerStop();    
  }

  onCaptured(audioData: ArrayBuffer) {
    if(this._ws_client) {
      if(this._isUserSpeaking) {
        this._ws_client.sendPcm(audioData);
      }
    }
  }

  onCaptureError(error: any) {
    console.error("Audio capture error:", error);
    this._listener?.onStatusChange("capture_error");
  }

  private capturerCreate() {
    this._audio_capturer = new AudioCapturer(this);
  }

  private async capturerStart() : Promise<void> {
    if(this._audio_capturer) {
      const ret = await this._audio_capturer.start();
      if(!ret) {
        this._listener?.onStatusChange("capture_start_error");
        console.error("Failed to start audio capturer");
      } else {
        console.log("Audio capturer started");
        this._isCapturing = true;
        this._listener?.onStatusChange("user speaking");
      }
    }
  }

  private playerCreate() {
    if (!this._audio_player) {
      this._audio_player = new AudioPlayer();
      this._audio_player.create();
    }
  }

  private playerClose() {
    if (this._audio_player) {
      this._audio_player.close();
      this._audio_player = null;
    }
  }

  private async capturerStop() {
     if(this._audio_capturer) {
      await this._audio_capturer.stop();
      this._isCapturing = false;
    }   
  }

  private waitForPlaybackCompleteAndStartCapture() {
    if (this._audio_player.isPlaybackCompleted()) {
      this._executePlayerStop();
      return;
    }

    const checkInterval = setInterval(() => {
      if (this._audio_player.isPlaybackCompleted()) {
        clearInterval(checkInterval);
        this._executePlayerStop();
      }
    }, 10);    
  }

  private _executePlayerStop() {
    this._audio_player.stop(); 
    this._isUserSpeaking = true;
    this._is_first_ai_pcm = true; 
    
    this._listener?.onStatusChange("user speaking");
  }  
}