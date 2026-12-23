# Design

Hush is named for what it does when you are not using it. The interface should feel like a reading room: quiet, well lit, everything where you expect it.

## The quiet line

One line carries the brand. It is flat when nothing is recorded, moves with the sound while recording, and becomes the timeline of a finished meeting, coloured by speaker. Where something was hushed it turns into dots. It is the only thing that moves on its own. Do not add a second ornament.

## Color

Tokens are in `hush/qml/Theme.qml`. Paper is a cool, nearly white tone; the side rail is a pale green grey; `lamp` (`#0B6B4B`, the green of a library lamp) marks the one main action and anything you can follow. Dark mode uses green slate, never black. No gradients. Recording is shown by the moving line and words, with one small red dot by the clock and no other alarm.

## Type

Instrument Sans at every size. Weight and size make the hierarchy. No all-caps labels, no monospace for times (tabular figures instead), no accent word inside a headline.

## Layout

Left aligned. One column of text at a readable width. Separate with space first, a hairline second, a box last. Round shapes are for things you press.

## Words

Say what happens: "Hapus 30 detik terakhir", not "Bersihkan buffer". Errors say what went wrong and what to do. Empty pages say how to begin. Sentence case everywhere. Every string exists in Indonesian and English.

## Quality floor

Visible keyboard focus, text contrast of at least 4.5:1, no meaning carried by color alone, and nothing moves if the system asks for reduced motion.
