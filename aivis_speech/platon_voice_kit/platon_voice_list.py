"""Called only from platon_voice_list.sh."""
import json
import subprocess
import sys
from urllib.parse import urlsplit

url, command = sys.argv[1].rstrip("/"), sys.argv[2]
try:
    # Not "*": curl.exe would expand it to the file names here and contact them as hosts.
    result = subprocess.run([command, "-sS", "--noproxy", urlsplit(url).hostname, "--connect-timeout", "5", url + "/speakers"], stdout=subprocess.PIPE, check=True)
    for speaker in json.loads(result.stdout):
        for style in speaker["styles"]:
            print(style["id"], speaker["name"], style["name"], sep="\t")
except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
    print(f"ERROR: {type(error).__name__}: {error}\nNext: start the engine (AivisSpeech) and run again.", file=sys.stderr)
    sys.exit(1)
print("Next: put the style_id of each speaker in voices.tsv.", file=sys.stderr)
