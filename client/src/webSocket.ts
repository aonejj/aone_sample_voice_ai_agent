
export interface IWebsocketListener {
  onOpen(): void;
  onClose(): void;
  onMessage(message: string): void;
  onPCM(pcmData: ArrayBuffer): void;
  onError(error: any): void;
}

export class WSClient {
  private ws: WebSocket;
  private listener: IWebsocketListener;

  constructor(url: string, listener: IWebsocketListener) {
    this.listener = listener;
    console.log("connecting to >>>>> ", url);
    this.ws = new WebSocket(url);
    this.ws.binaryType = "arraybuffer"

    this.ws.onopen = () => {
      console.log("connected");
      this.listener.onOpen();
    };

    this.ws.onmessage = (event) => {
      if(typeof event.data === "string") {
        console.log("received message:", event.data);
        this.listener.onMessage(event.data);
      } else if(event.data instanceof ArrayBuffer) {
        console.log("received pcm data...");
        this.listener.onPCM(event.data);
      } else {
        console.log(">>>> ws.onmessage else");
      }
    };

    this.ws.onclose = () => {
      console.log("disconnected");
      this.listener.onClose();
    };

    this.ws.onerror = (err) => {
      console.error("ws error", err);
      this.listener.onError(err);
    };
  }

  send(message: string) {
    this.ws.send(message);
  }

  sendPcm(pcmData: ArrayBuffer) {
    if(this.ws.readyState === WebSocket.OPEN) {
      console.log("sending pcm data...");
      this.ws.send(pcmData);
    }
  }
}