#!/usr/bin/env python3
import json

# Read all the files
with open('C:/Users/deepa/Downloads/halfscoop-agent/halfscoop-setup.py', 'r') as f:
    setup_content = f.read()

with open('C:/Users/deepa/Downloads/halfscoop-agent/halfscoop-reels/tools/render_reel.py', 'r') as f:
    render_reel_content = f.read()

with open('C:/Users/deepa/Downloads/halfscoop-agent/halfscoop-reels/tools/specs/versus.json', 'r') as f:
    versus_content = f.read()

# Find FILES = { and the closing }
files_start = setup_content.find("FILES = {")
files_end = setup_content.find("\n}\n", files_start)  # Find closing brace after FILES

# Read first 100 lines to get the header
lines = setup_content.split('\n')

# Build header (everything before FILES)
header_lines = []
for line in lines:
    if line.strip().startswith("FILES = {"):
        break
    header_lines.append(line)

# Build the FILES dict with actual content
# Use a different approach: write each file separately in setup.py
# and have setup.py read them from a bundled location

# Actually, let's just update the two placeholder lines directly
# The issue is the escape sequences in raw strings

# Let's write a simpler approach: use regular triple quotes instead of raw strings
# for the render_reel.py content

new_setup = setup_content
# Replace the two lines with actual content
new_setup = new_setup.replace(
    "\t'tools/render_reel.py': r'''PLACEHOLDER - actual content will be installed''',",
    "\t'tools/render_reel.py': '''{0}''',".format(render_reel_content)
)
new_setup = new_setup.replace(
    "\t'tools/specs/versus.json': r'''PLACEHOLDER''',",
    "\t'tools/specs/versus.json': '''{0}''',".format(versus_content)
)

with open('C:/Users/deepa/Downloads/halfscoop-agent/halfscoop-setup.py', 'w') as f:
    f.write(new_setup)

print("Updated setup file - content was embedded")
print("render_reel.py length:", len(render_reel_content))
print("versus.json length:", len(versus_content))