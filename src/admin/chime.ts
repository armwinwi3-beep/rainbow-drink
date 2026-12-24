let audio: AudioContext | undefined

/** เบราว์เซอร์ให้เล่นเสียงได้หลังผู้ใช้กดอะไรสักอย่างในหน้าเท่านั้น */
export async function enableSound() {
  audio ??= new AudioContext()
  await audio.resume()
}

export function chime() {
  if (audio?.state !== 'running') return
  for (const [i, pitch] of [784, 988, 1319].entries()) {
    const start = audio.currentTime + i * 0.16
    const tone = audio.createOscillator()
    const volume = audio.createGain()
    tone.frequency.value = pitch
    volume.gain.setValueAtTime(0.3, start)
    volume.gain.exponentialRampToValueAtTime(0.001, start + 0.5)
    tone.connect(volume).connect(audio.destination)
    tone.start(start)
    tone.stop(start + 0.5)
  }
}
