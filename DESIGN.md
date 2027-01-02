# The design of Automedia's window

This is about the window, in `window/`. It is not a look for the compositions: they look however their author wants.

## What the window is for

Agents make the pictures and films. A person looks, says what to change, approves and exports. So the picture is the largest thing in the window, and the three answers under it are the most visible controls: **Say what to change**, **Approve** and **Export**.

[`window/person.md`](window/person.md) lists everything a person can do, how often they need it, and where it is. Put something new where its frequency says:

- **Always:** in sight on the screen.
- **Often or sometimes:** one click or key away, under More tools, in the Values panel, or on the thing itself.
- **Rarely:** in the Menu, with its key.

The search (Ctrl K) finds all of them.

## Where the look comes from

Colours, type, sizes, icons, movement and every control come from the kit, `kit/pkg/look`, which the window shares with other tools. Use its names, such as `auto.look.color.page_hint()` or `auto.look.type.BODY`, never a colour or size of your own. What only Automedia has is drawn with the same names.

There is one look, and it is dark and grey, so that the colours on the screen are the picture's.

## The places

**The wall** shows all compositions, newest first. Each hangs in its own shape, with its name and length. A yellow dot means that a remark waits for an agent. Typing searches. The projects stand in a list beside it.

**The stage** shows one composition. From top to bottom:

1. The bar: Menu, the way back to all compositions, undo and redo, the name and length, and an update when there is one.
2. The picture. Click it to say something about that spot. Values, Remarks and Layers are at its bottom left, More tools at its bottom right.
3. The tape, for anything that lasts. The needle stands still in the middle and the film runs under it. What is before the needle is darker. Remarks and parts are marked where they belong.
4. One line of words at the left, then the time and the play button, then the three answers.

**A panel** opens at the right, one at a time, and the picture makes room. In a small window it lies over the picture.

An image has no tape and no play button.

## How it behaves

- **Nothing important is one letter away.** No single letter approves, sends, deletes or exports.
- **Everything done by hand can be undone,** also a deletion.
- **The person approves what they see.** While a frame isn't drawn yet, Approve is grey and the line says what it waits for.
- **Nothing they wrote is lost.** A half-written remark is there again after a crash, an update or a restart.
- **The window never waits with them.** Heavy pictures are drawn in the background. A film that is too heavy plays at half size, and is sharp when it stops.
- **Only what happened is shown.** An agent's name, a step or a number comes from the engine, never from a guess.
- **Escape leads out,** one step at a time, as far as the wall.

## Words

Short, plain, and about what the person wants: "Say what to change", "Make the MP4". An error says what is wrong and offers what to do next, such as "Try again" or "Tell your agent". No internal names, and no codes.

## Before it is done

Look at pictures at 1280×800 and 1000×640, and try the place empty, loading, failing and full. `kit/tools/walk app.json` opens every button, menu and command, and checks that each leads back.
