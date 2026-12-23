# Design

Hush is named for what it does when you are not using it. The interface should feel like a reading room: quiet, well lit, everything where you expect it.

## The quiet line

One line carries the brand. It behaves like a real string: flat when nothing is recorded, moving with the sound while recording, and answering the pointer when you touch it. A finished meeting keeps its line as a timeline coloured by speaker, and as the voice print on its cover. Where something was hushed it turns into dots. People may choose how it is drawn (silk, thread, bars, dots), but it is always the same line, and the only thing that moves on its own. It stops costing anything once it is still. Do not add a second ornament.

## The frame

Hush draws its own title bar, so there is one logo, one row of controls and one surface. The sidebar and the bar are the `room`; content lies on it as a sheet of `paper` with round corners. The command bar in the middle reaches everything from the keyboard with Ctrl+K.

## Color

Six rooms live in `hush/qml/rooms.js`, each with a day and a night: Reading room, Snowfall, Observatory, Theatre, Harbour and Gallery. A room is seven tokens (`room`, `paper`, `lift`, `ink`, `soft`, `rule`, `lamp`). `lamp` marks the one main action and anything you can follow, and tints the logo. People may slide the lamp to any hue; `Theme.tint` keeps it readable. `tests/test_look.py` checks the contrast of every room, so add rooms there without fear. No gradients. Recording is shown by the moving line and words, with one small red dot by the clock and no other alarm.

## Type

Instrument Sans at every size. Notes can be read in another face, and all text follows the chosen size, so use `Theme.px(n)`, never a bare number. Weight and size make the hierarchy. No all-caps labels, no monospace for times (tabular figures instead), no accent word inside a headline.

## Layout

Left aligned. One column of text at a readable width. Separate with space first, a hairline second, a box last. Round shapes are for things you press.

## Words

Say what happens: "Hapus 30 detik terakhir", not "Bersihkan buffer". Errors say what went wrong and what to do. Empty pages say how to begin. Sentence case everywhere. Every string exists in Indonesian and English.

## Quality floor

Visible keyboard focus, text contrast of at least 4.5:1, no meaning carried by color alone, and nothing moves if the system, or the person in Settings, asks for reduced motion.
