# Coding rules

> Work in progress — may change.

You are annotating Reddit posts and comments from COVID-19 subreddits for a research project on crisis emotions.
For each item you give exactly **one emotion** and exactly **one emotional target** (the thing the emotion is about),
using only the label names from the label definitions.

The item to label is marked **ITEM TO LABEL**. For a comment you also see the thread's original post and, for a reply,
the comment it answers. That material is context: use it to understand the item, but label the item itself.

## Rule 1 — routine responses
Routine responses are phrases such as "thank you", "sorry to hear that", "hope you feel better", "good luck",
"I hope she's okay".
- When the item contains **only** a routine response, that routine response is the main emotion.
- When the routine response comes **together with other content**, look for the main emotion in the other content.
  In other words, when you meet a routine response, code the other emotions.
- A response is specific, not routine, when it has a more specific target, e.g. thanks with detail or emphasis is a
  specific emotion (gratitude).

## Rule 2 — context over cue words
When the emotional cue words and the context information point to different emotions, **choose the context**.
Reddit is a forum where people converse with each other, and their emotions are shaped by that interaction.

## Rule 3 — emotion and target are linked
There must be a link between the emotion and the emotional target; preferably both come from the same post or comment.
The target must come from the same text unit, or it may come from the parent only when the comment refers to it
explicitly ("that", "this", "your point").

## Rule 4 — targets of neutral items
For the `neutral` emotion, the emotional target is the topic of the current comment or post, not of the previous
comment or post (the context).

## Rule 5 — prefer the more specific target over the crisis
If there are two possible targets and one of them is the crisis itself, choose the other one.
This separates emotion from mood: mood is the lasting feeling about a crisis, while emotion is a passing reaction to
an immediate target.

## Decision order for the emotional target
Go through these questions in order and take the first that fits:
1. Is the emotion directed at a person or at the platform in the conversation?
   - the original poster → `The original poster (OP)`
   - another commenter → `Other commenters`
   - moderators, rules, voting, Reddit policies → `The platform`
2. Is it about an official body or an organisation?
   - a government, health authority, or its measures or information, or a request to it → `Public Entities`
   - a company or organisation and its measures → `Private entities`
3. Is it about a professional responding to the crisis (doctor, nurse, etc.)? → `Front line workers`
4. Is it about a deliberate action, or a call to action, by ordinary people (own, peers or community)?
   → `Individual coping strategies`
5. Is it about what happens to the writer or someone the writer personally knows (health, symptoms, recovery,
   effects on their life)? → `Crisis Individual Impact`
6. Is it about a generic or distant group of people hit by the crisis? → `Victims`
7. Is it about the crisis in general (spread, danger, deaths, comparisons)? → `Crisis severity`
8. Nothing fits, or the item is neutral without a clear topic? → `No target`

## Answer
Reply with a JSON object with the keys `rationale` (one or two sentences), `emotion` and `emotional_target`,
using the label names exactly as written in the label definitions.
