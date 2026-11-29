"""Original quiet electric-motor loop, additive synthesis, no third-party recording."""
import math, pathlib, struct, wave
p=pathlib.Path('unity/AthenHill/Assets/AthenHill/Art/KaraveenVehicles20261128/Audio/mule-electric-drive.wav')
p.parent.mkdir(parents=True,exist_ok=True)
sr=24000; seconds=4
with wave.open(str(p),'wb') as w:
 w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr)
 data=bytearray()
 for i in range(sr*seconds):
  t=i/sr
  # Integral frequencies and four-second modulation make the loop seamless.
  a=(.30*math.sin(2*math.pi*72*t)+.13*math.sin(2*math.pi*144*t)+.055*math.sin(2*math.pi*288*t)+.025*math.sin(2*math.pi*576*t))*(.94+.06*math.sin(2*math.pi*.25*t))
  data+=struct.pack('<h',round(a*24000))
 w.writeframes(data)
print(p)
