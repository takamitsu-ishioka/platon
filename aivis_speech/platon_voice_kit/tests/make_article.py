"""Write a note-like API response whose HTML has the structure seen on 2026-12-18. Used only by kit_test.sh."""
import json
import sys
P = '<p name="x" id="x">{}</p>'
E = P.format("<br>")
body = ('<h2 name="x" id="x">私：</h2>' + E + P.format('問いの一行目？<br><br>・誰から見て<br>・誰が<br><br>分からない。<br>') + E
        + '<h2>ChatGPT:</h2>' + E + P.format('これは、実は<strong>劣化</strong>の問題ですね。<br>二行目 &amp; 記号。<br>') + E
        + '<h2>見出し</h2>' + E + '<pre><code>E(o,h,p,c,a)</code></pre>' + E
        + '<figure><img src="https://assets.example/t1.png" alt="table1.png" width="1" height="1"><figcaption>table1.png</figcaption></figure>' + E
        + '<ul><li>' + P.format('項目一') + '</li><li>' + P.format('項目二') + '</li></ul>'
        + P.format('つまり、<strong>途中の太字。</strong><br><strong>独立した太字。</strong><br>なお、続き。<br>') + '<pre><code>用語とは：\n説明です。</code></pre>'
        + P.format('結び。<br><br>#シン・対話篇 #概念<br>'))
json.dump({"data": {"name": "題", "body": body, "publish_at": "2026-12-13T07:01:20.000+09:00", "note_url": "https://note.com/a/n/n1",
                    "eyecatch": "https://assets.example/e.png?width=1280", "remained_char_num": 0}}, sys.stdout, ensure_ascii=False)
