class LevelMeterProcessor extends AudioWorkletProcessor {
  process(inputs) {
    const input = inputs[0];
    if (input && input[0]) {
      const ch = input[0];
      let sum = 0;
      for (let i = 0; i < ch.length; i++) sum += ch[i] * ch[i];
      const rms = Math.sqrt(sum / ch.length);
      this.port.postMessage({ rms });
    }
    return true;
  }
}
registerProcessor('level-meter', LevelMeterProcessor);
