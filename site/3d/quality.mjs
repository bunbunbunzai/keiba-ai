// Use observed frame times after the first paint. A single shader compilation or
// a backgrounded tab should not permanently change the quality of a replay.
export function createQuality(width, device, forceHigh) {
  const limited = (device.deviceMemory > 0 && device.deviceMemory <= 3) ||
    (device.hardwareConcurrency > 0 && device.hardwareConcurrency <= 4);
  let level = forceHigh ? 2 : limited ? 0 : width < 600 ? 1 : 2;
  const samples = [];
  let slowWindows = 0;
  return {
    get level() { return level; },
    pixelRatio(dpr) {
      return level === 2 ? Math.min(dpr, 1.75) : level === 1 ? Math.min(dpr, 1.25) : Math.min(dpr, 0.75);
    },
    observe(seconds) {
      if (forceHigh || level === 0 || seconds <= 0 || seconds > 2) return false;
      samples.push(seconds);
      if (samples.length < 10) return false;
      samples.sort((a, b) => a - b);
      const typical = (samples[4] + samples[5]) * 0.5;
      samples.length = 0;
      slowWindows = typical > 1 / 30 ? slowWindows + 1 : 0;
      if (typical < 0.085 && slowWindows < 2) return false;
      level--;
      slowWindows = 0;
      return true;
    },
  };
}
