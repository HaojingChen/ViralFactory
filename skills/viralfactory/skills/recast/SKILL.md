---
name: vf-recast
description: "真人换角（ViralFactory 技能）：保留原片的动作和镜头，把角色换成你的人。Replaces the people or characters in an existing video with the user's own pictures, shot by shot, keeping the background, motion, camera, cuts and sound, on whichever video model the user can reach (local or cloud). Use it when the user wants to swap, replace or recast someone in a clip (换角色, 视频换人, 把视频里的人换成这张图). Needs the ViralFactory runtime (vf)."
---

# 真人换角 (recast) — a ViralFactory skill

保留原片的动作和镜头，把角色换成你的人。

The method is the ViralFactory skill itself: read `<viralfactory>/types/recast/README.md` and follow it from
step 0 (cut the source into shots, find the cast, plan generation windows, one confirmation
card with the model, the shots and the cost, generate, review shot by shot, redo what fails,
assemble with the original sound). `<viralfactory>` is the `viralfactory` skill, installed
beside this one or wherever `$VF_ROOT` points; without it, tell the user this skill needs
ViralFactory installed.

What this skill adds is only the starting point people see: they bring a source video and one
picture per character, and say who becomes whom ("女主换成照片 1，男主换成照片 2").
Ask for anything missing in that one confirmation card, not in a string of questions.

ViralFactory does not remove watermarks, logos or platform marks. When the source carries
one, say on the card that it will stay in the result, and that recasting someone else's
video needs the owner's permission.

Nothing is generated before the user confirms the card; the model, what is uploaded and the
cost are on it. Show the result side by side with the source.

## Examples

No example films ship with this skill. Recasts made with it are on the project page:
https://haojingchen.github.io/ViralFactory/
