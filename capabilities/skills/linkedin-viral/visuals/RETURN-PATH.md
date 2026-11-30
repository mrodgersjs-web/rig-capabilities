# Return path for a held image

## Judge reasons

- The held image's gate record carries the judge labels and probabilities.
- The reasons are copied into the return note word for word.
- The return note names the brief and the draft id.
- A held image never moves into a packet.

## Render lane

The art returns to the render lane (the image generation step that made it) with the judge reasons attached. The copy lane does not edit art: it does not crop, recolor or retouch a held image. The render lane makes a new file with a new sha256 and the image gate runs again on that file.
