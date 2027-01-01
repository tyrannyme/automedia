# What the person says, and what you answer

A person looks at a composition in Automedia's window, points at something and says what to change.
That is a remark. The same words and states are used by the other Auto tools.

## For an agent

| Tool            | What it does                                                                                                                           |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| `remark_wait`   | Waits for the next remark and takes it. Comes back at once when there is one. `{}` means nothing was said in that time: call it again. |
| `remark_list`   | Lists remarks. Takes none.                                                                                                             |
| `remark_show`   | One remark, with its picture and all answers. Looking takes nothing. With `take` it is yours, if nobody else has it.                   |
| `remark_answer` | Says what you did, or asks back. Refused, with their name, while another agent has it.                                                 |

Give your name as `holder`, the same one as in `claim_composition`. What you took is yours for 30 minutes
after the engine last heard from you with that name. Then it is free again.

A remark has:

- `text`: what they said. It may be empty when a mark says it all.
- `view`: `time` in seconds and `frame`, the moment they mean. With `to` it is about a stretch of time.
- `marks`: where they pointed, `at` in percent of the picture, across then down. `n` is the number on the picture.
- `picks`: the layers that were picked, `id` and `name`.
- the picture they saw, with the marks on it. `pictureFile` is where it lies. Where there is none, `noPicture` says why.

| State      | Who has the next word                             |
| ---------- | ------------------------------------------------- |
| `waiting`  | the agent. `takenBy` says who works on it         |
| `answered` | the person: they look, and write back or close it |
| `done`     | nobody                                            |

When the person approves the composition you wait for, `remark_wait` answers `{"approved":true}`. Approving closes all of its
remarks. Any change to the composition after that takes the approval back.

## For the window

`window…` operations exist only for the window of the same version. They aren't offered as tools and can change at any time.

- `windowLibrary`: every composition with its lease, its remarks and whether it is approved.
- `windowOpen`: all of one: settings, media, controls, remarks, the last things that happened, its folder, and in `lost` the tracks whose file is gone.
- `windowEdit`: changes by hand, all or none. Each of `changes` has `kind` (`track`, `marker`, `control` or `setting`), `id`, `from` and `to`, null for what isn't
  there. It is refused when something else than `from` stands there. Undo is the same list with `from` and `to` the other way round.
- `windowRemarks`: all remarks of one.
- `windowRemark`: `act` is `make`, `write back`, `done`, `reopen`, `delete`, `put back` or `restore`. `restore` takes a step
  back and is refused when something else happened to the remark since.
- `windowApprove`: `verdict` is `ready` or `none`. `seen` is the `updatedAt` and `files` the print of the files the person looked at: it is refused when either
  is another one now. Gives `closed`, what it closed. With `none` and that list those remarks are open again, and `left` counts the ones something happened to since.
- `windowPutBack`: gets a composition out of the trash, at `index`.

## What a composition is

`kind` is `image`, `film` or `sound`, in `composition.json`, once somebody said it. Until then Automedia looks at a few moments of it, and answers with
its guess and `"kindGuessed":true`. A guess lies in `.automedia/kind.json`, changes nothing of the composition, and is made again after a change. In doubt it is a film.

## On disk

`<composition>/.remarks/<id>.json` and `<id>.png`. A deleted remark is called `<id>.gone`. The approval is `<composition>/.review.json`, and stands
while its `seen` is the composition's `updatedAt` and nobody changed the files beside it: `files` is a print of their names, lengths and times. Nothing here goes into an export or a saved project.
