# PLATON — A "Moving View" of Reasoning

[日本語](README.md)  

PLATON is a tool for making static web pages that stream the logs of conversations or work as plain text, pause at key points, and show explanations in speech bubbles.  
No video and no server are needed. The finished page works just by opening `index.html` in a browser.  

- Demo: https://takamitsu-ishioka.github.io/survival-strategy/platon/  
- How it came about (note article): "PLATON - A 'Moving View' of Reasoning"  

## Concept

- PLATON is for showing the process of reasoning. It makes observable not only the conclusions but also the discarded ideas, the moments when premises were overturned, and the paths that were backtracked  
- It is one of the views of LLint (a tool for handling natural-language propositions and logical structures). Static writing, such as a note article, amounts to a "PLATON that does not move"  
- Responsibilities are separated. The AI writes the summary, selects the turning points, and writes the explanations. Fixed components handle the playback engine, the appearance, the assembly of the HTML and ZIP, and the data validation  

## Status

Work has only just begun. The components, originally created as a ChatGPT skill, will be moved here.  
This repository is the canonical source of PLATON ([AGENTS.md](AGENTS.md)).  

## Terms of Use

You are free to modify and redistribute it. When you do, please keep the credit (Author: 山田喜三郎) ([LICENSE](LICENSE)).
