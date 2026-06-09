class PCMProcessor extends AudioWorkletProcessor {

  process(inputs, outputs, parameters) {

    const input = inputs[0];

    if (!input || input.length === 0) {
      return true;
    }

    const samples = input[0]; // Float32Array (mono)

    if (!samples) {
      return true;
    }

    const pcm16 = new Int16Array(samples.length);

    for (let i = 0; i < samples.length; i++) {

      let s = samples[i];

      s = Math.max(-1, Math.min(1, s));

      pcm16[i] =
        s < 0
          ? s * 0x8000
          : s * 0x7fff;
    }

    this.port.postMessage(pcm16.buffer, [pcm16.buffer]);

    return true;
  }
}

registerProcessor('pcm-processor', PCMProcessor);