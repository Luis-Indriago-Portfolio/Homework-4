import rtmidi
import sounddevice as sd
import numpy as np
import time

class Note:
    def __init__(self, note, sampleR):
        self.note = note
        self.frequency = 440.0 * (2.0 ** ((note - 69) / 12.0))
        self.sampleR = sampleR
        self.phase = 0.0
        self.envelope = 0.0
        self.releasing = False
        self.attack = 1 / (0.01 * sampleR)
        self.release = 1 / (0.01 * sampleR)
    
    def generateSample(self, amplitude):
        sawtooth = amplitude * ((self.phase * 2) - 1)
        sample = sawtooth * self.envelope
        if not self.releasing and self.envelope < 1.0:
            self.envelope = min(1.0, self.envelope + self.attack)
        elif self.releasing and self.envelope > 0:
            self.envelope = max(0.0, self.envelope - self.release)
        self.phase += self.frequency / self.sampleR
        if self.phase >= 1.0:
            self.phase -= 1.0
        return sample

    def is_finished(self):
        return self.releasing and self.envelope == 0.0
    
    def note_off(self):
        self.releasing = True




def main():
    sampleR = 48000
    amplitude = 0.708  
    note_playing = None
    midiIn = rtmidi.MidiIn()
    midiIn.open_port(0)
    def callback(outdata, frames, time, status):
        nonlocal note_playing
        for i in range(frames):
            if note_playing:
                sample = note_playing.generateSample(amplitude)
                outdata[i, 0] = sample
                outdata[i,1] = sample
            else:
                outdata[i, 0] = 0.0
                outdata[i,1] = 0.0
            if note_playing and note_playing.is_finished():
                note_playing = None
    stream = sd.OutputStream(sampleR, channels=2, callback=callback)
    stream.start()
    try:
        while True:
            msg = midiIn.get_message()
            if msg is not None:
                if isinstance(msg, tuple) and len(msg) >= 2:
                    msg_data = msg[0]  
                else:
                    msg_data = msg
                if isinstance(msg_data, (list, tuple)) and len(msg_data) >= 3:
                    status = msg_data[0]
                    note = msg_data[1]
                    velocity = msg_data[2]
                    command = status >> 4
                if command == 9:
                    if velocity == 0:
                        if note_playing and note_playing.note == note:
                            note_playing.note_off()
                    else:
                        note_playing = Note(note, sampleR)
                elif command == 8:
                    if note_playing and note_playing.note == note:
                        note_playing.note_off()
            else:
                time.sleep(0.001)
    except KeyboardInterrupt:
        stream.stop()
        stream.close()
    
    
if __name__ == "__main__":
    main()


