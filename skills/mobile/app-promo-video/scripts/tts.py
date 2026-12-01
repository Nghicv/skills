# ElevenLabs text-to-speech with character timestamps, for word-timed captions.
# usage: python3 tts.py <voice_id> <out_without_ext> "<text>"
# Writes <out>.mp3 and <out>.json ({text, chars, start, end}).
# The key is read from ELEVENLABS_API_KEY, falling back to the login shell so it never has to be
# exported into the agent's environment or printed.
import base64
import json
import os
import subprocess
import sys
import urllib.request

voice, out, text = sys.argv[1], sys.argv[2], sys.argv[3]
key = os.environ.get('ELEVENLABS_API_KEY') or subprocess.run(
    [os.environ.get('SHELL', 'zsh'), '-ic', 'printf %s "$ELEVENLABS_API_KEY"'],
    capture_output=True, text=True).stdout.strip().splitlines()[-1].strip()
body = json.dumps({
    'text': text,
    'model_id': os.environ.get('TTS_MODEL', 'eleven_multilingual_v2'),
    'voice_settings': {'stability': 0.45, 'similarity_boost': 0.8, 'style': 0.35},
}).encode()
req = urllib.request.Request(
    f'https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128',
    data=body, headers={'xi-api-key': key, 'Content-Type': 'application/json'})
d = json.load(urllib.request.urlopen(req))
open(out + '.mp3', 'wb').write(base64.b64decode(d['audio_base64']))
a = d['alignment']
json.dump({'text': text, 'chars': a['characters'], 'start': a['character_start_times_seconds'],
           'end': a['character_end_times_seconds']}, open(out + '.json', 'w'), ensure_ascii=False)
print(out, round(a['character_end_times_seconds'][-1], 2))
