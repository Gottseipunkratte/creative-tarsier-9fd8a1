class AudioManager {
  private ctx: AudioContext | null = null;

  private init() {
    if (!this.ctx) {
      this.ctx = new (window.AudioContext || (window as any).webkitAudioContext)();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume();
    }
  }

  resume() {
    this.init();
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume();
    }
  }

  playBeer() {
    this.resume();
    if (!this.ctx) return;
    const osc = this.ctx.createOscillator();
    const gain = this.createGain(0.3);
    if (!gain) return;

    osc.type = 'sine';
    osc.frequency.setValueAtTime(880, this.ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(1200, this.ctx.currentTime + 0.1);

    gain.gain.exponentialRampToValueAtTime(0.01, this.ctx.currentTime + 0.2);

    osc.connect(gain);
    gain.connect(this.ctx.destination);

    osc.start();
    osc.stop(this.ctx.currentTime + 0.2);
  }

  playFart() {
    this.resume();
    if (!this.ctx) return;
    const osc = this.ctx.createOscillator();
    const gain = this.createGain(0.4);
    if (!gain) return;
    const filter = this.ctx.createBiquadFilter();

    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(80, this.ctx.currentTime);
    osc.frequency.linearRampToValueAtTime(40, this.ctx.currentTime + 0.5);

    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(400, this.ctx.currentTime);

    gain.gain.exponentialRampToValueAtTime(0.01, this.ctx.currentTime + 0.5);

    osc.connect(filter);
    filter.connect(gain);
    gain.connect(this.ctx.destination);

    osc.start();
    osc.stop(this.ctx.currentTime + 0.5);
  }

  playCrash() {
    this.resume();
    if (!this.ctx) return;
    const bufferSize = this.ctx.sampleRate * 0.5;
    const buffer = this.ctx.createBuffer(1, bufferSize, this.ctx.sampleRate);
    const data = buffer.getChannelData(0);

    for (let i = 0; i < bufferSize; i++) {
      data[i] = Math.random() * 2 - 1;
    }

    const noise = this.ctx.createBufferSource();
    noise.buffer = buffer;

    const filter = this.ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(1000, this.ctx.currentTime);
    filter.frequency.exponentialRampToValueAtTime(100, this.ctx.currentTime + 0.5);

    const gain = this.createGain(0.5);
    if (!gain) return;
    gain.gain.exponentialRampToValueAtTime(0.01, this.ctx.currentTime + 0.5);

    noise.connect(filter);
    filter.connect(gain);
    gain.connect(this.ctx.destination);

    noise.start();
  }
  
  async playParty() {
    this.resume();
    if (!this.ctx) return;

    try {
      const response = await fetch('/party.mp3');
      if (!response.ok) {
        throw new Error(`Failed to fetch party sound: ${response.status}`);
      }
      
      const contentType = response.headers.get('content-type');
      if (contentType && contentType.includes('text/html')) {
        throw new Error('Fetched content is HTML, not audio.');
      }

      const arrayBuffer = await response.arrayBuffer();
      const audioBuffer = await this.ctx.decodeAudioData(arrayBuffer);

      const source = this.ctx.createBufferSource();
      source.buffer = audioBuffer;
      
      const gain = this.createGain(0.8);
      if (!gain) return;
      
      source.connect(gain);
      gain.connect(this.ctx.destination);
      
      source.start();
      // Stop after 10 seconds if the song is longer
      source.stop(this.ctx.currentTime + 10);
    } catch (error) {
      console.warn('Party sound file missing or invalid, playing fallback:', error);
      this.playPartyFallback();
    }
  }

  private playPartyFallback() {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    
    // A simple rhythmic bassline fallback
    for (let i = 0; i < 40; i++) {
      const osc = this.ctx.createOscillator();
      const gain = this.createGain(0.5);
      if (!gain) continue;
      
      osc.type = 'sine';
      osc.frequency.setValueAtTime(60, now + i * 0.25);
      osc.frequency.exponentialRampToValueAtTime(30, now + i * 0.25 + 0.1);
      
      gain.gain.exponentialRampToValueAtTime(0.01, now + i * 0.25 + 0.2);
      
      osc.connect(gain);
      gain.connect(this.ctx.destination);
      
      osc.start(now + i * 0.25);
      osc.stop(now + i * 0.25 + 0.2);
    }
  }

  async playSalatSpruch() {
    this.resume();
    if (!this.ctx) return;

    try {
      const response = await fetch('/salat.mp3');
      if (!response.ok) {
        throw new Error(`Failed to fetch sound: ${response.status} ${response.statusText}`);
      }
      
      const contentType = response.headers.get('content-type');
      if (contentType && contentType.includes('text/html')) {
        throw new Error('Fetched content is HTML, not audio. The file might be missing.');
      }

      const arrayBuffer = await response.arrayBuffer();
      const audioBuffer = await this.ctx.decodeAudioData(arrayBuffer);

      const source = this.ctx.createBufferSource();
      source.buffer = audioBuffer;
      
      const gain = this.createGain(1.0);
      if (!gain) return;
      
      source.connect(gain);
      gain.connect(this.ctx.destination);
      
      source.start();
    } catch (error) {
      console.warn('Salat sound file missing or invalid, playing fallback synthesized sound:', error);
      this.playSalatFallback();
    }
  }

  private playSalatFallback() {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    
    // A series of funny "boop" sounds to represent "jetz habt ihr den salat"
    const notes = [440, 554, 659, 880]; // A4, C#5, E5, A5
    notes.forEach((freq, i) => {
      const osc = this.ctx!.createOscillator();
      const gain = this.createGain(0.1);
      if (!gain) return;
      
      osc.type = 'square';
      osc.frequency.setValueAtTime(freq, now + i * 0.1);
      
      gain.gain.exponentialRampToValueAtTime(0.01, now + i * 0.1 + 0.08);
      
      osc.connect(gain);
      gain.connect(this.ctx!.destination);
      
      osc.start(now + i * 0.1);
      osc.stop(now + i * 0.1 + 0.1);
    });
  }

  playPoliceSiren() {
    this.resume();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    
    // Create a oscillating siren sound
    for (let i = 0; i < 10; i++) {
      const osc = this.ctx.createOscillator();
      const gain = this.createGain(0.2);
      if (!gain) continue;
      
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(440, now + i * 0.5);
      osc.frequency.exponentialRampToValueAtTime(880, now + i * 0.5 + 0.25);
      osc.frequency.exponentialRampToValueAtTime(440, now + i * 0.5 + 0.5);
      
      gain.gain.linearRampToValueAtTime(0.2 * this.masterVolume, now + i * 0.5 + 0.4);
      gain.gain.linearRampToValueAtTime(0, now + i * 0.5 + 0.5);
      
      osc.connect(gain);
      gain.connect(this.ctx.destination);
      
      osc.start(now + i * 0.5);
      osc.stop(now + i * 0.5 + 0.5);
    }
  }

  private menuMusicSource: AudioBufferSourceNode | null = null;
  private menuMusicGain: GainNode | null = null;
  private masterVolume: number = 0.4;

  private ensureMenuGain() {
    this.init();
    if (this.ctx && !this.menuMusicGain) {
      this.menuMusicGain = this.ctx.createGain();
      this.menuMusicGain.gain.setValueAtTime(this.masterVolume, this.ctx.currentTime);
      this.menuMusicGain.connect(this.ctx.destination);
    }
  }

  setVolume(volume: number) {
    this.masterVolume = volume;
    this.ensureMenuGain();
    if (this.menuMusicGain && this.ctx) {
      try {
        this.menuMusicGain.gain.cancelScheduledValues(this.ctx.currentTime);
        this.menuMusicGain.gain.linearRampToValueAtTime(volume, this.ctx.currentTime + 0.1);
      } catch (e) {
        this.menuMusicGain.gain.value = volume;
      }
    }
  }

  private createGain(baseVolume: number = 1.0): GainNode | null {
    if (!this.ctx) return null;
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(baseVolume * this.masterVolume, this.ctx.currentTime);
    return gain;
  }

  private isMenuMusicLoading: boolean = false;

  async playMenuMusic() {
    this.ensureMenuGain();
    if (!this.ctx || this.menuMusicSource || this.isMenuMusicLoading) return;

    this.isMenuMusicLoading = true;
    try {
      const response = await fetch('/menu.mp3');
      if (!response.ok) throw new Error('Menu music not found');
      
      const arrayBuffer = await response.arrayBuffer();
      const audioBuffer = await this.ctx.decodeAudioData(arrayBuffer);

      // Check if it was stopped while loading
      if (!this.isMenuMusicLoading) return;

      this.menuMusicSource = this.ctx.createBufferSource();
      this.menuMusicSource.buffer = audioBuffer;
      this.menuMusicSource.loop = true;

      this.menuMusicSource.connect(this.menuMusicGain!);
      this.menuMusicSource.start();
    } catch (error) {
      console.warn('Menu music failed to load:', error);
    } finally {
      this.isMenuMusicLoading = false;
    }
  }

  stopMenuMusic() {
    this.isMenuMusicLoading = false;
    if (this.menuMusicSource) {
      try {
        this.menuMusicSource.stop();
      } catch (e) {
        // Already stopped or not started
      }
      this.menuMusicSource = null;
    }
  }
}

export const audioManager = new AudioManager();
