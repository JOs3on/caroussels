---
name: carousel-factory
description: Plan, write, render, and review photo-led Instagram carousels with two standalone hooks, a five-format rotation, and optional comment-to-DM offers. Use for individual decks, recurring series, and creative tests.
---

# Carousel Factory

Create Instagram carousels around one audience, one situation, and one useful payoff. Use the account’s language. For a Québec consumer audience, write natural French Canadian and name familiar situations and objects. The workflow below is complete on its own. [Adrian Solarz’s case study](https://x.com/adriansolarzz/status/2055831018104361239) is the source for the double hook and rotation.

## Choose a format and rotate it

| Format | Use it when | Body structure | Signal to watch |
| --- | --- | --- | --- |
| Hear me out | A familiar assumption deserves a challenge | State the claim, show why it matters, and defend it with examples | Substantive comments |
| Non-negotiables | The reader needs standards for a recurring decision | One rule per slide with an example of applying it | Saves per reach |
| Green flags | The reader wants to spot good choices or send advice to someone | One observable positive signal per slide | Shares per reach |
| Ranked list | The reader has several viable options | State the criterion and count down to #1. Explain each placement | Completion if available, otherwise saves per reach |
| Before and after | The value is clearest through a visible change | Show the starting point, pivotal steps, and finished result | Saves and shares per reach |

For one deck, choose the format that fits its payoff. For a new series, cycle through all five formats on one audience and related topics before repeating a format. Use the best fit for the topic first, then try an unused format on the next suitable topic. Track the format, hook, topic, visual style, and offer. Compare results at the same post age, such as 48 hours, and repeat promising formats before committing. Use saves, shares, follows, or keyword replies per 1,000 accounts reached as appropriate. Treat the case study’s results as hypotheses for this account.

For a reference-led test, pick a niche TikTok account with several posts that repeat a recognizable opening. Record the links, the recurring structure and what viewers are promised. Write a fresh hook pair, examples and payoff in the account’s own voice. Label the test as a reference adaptation or map it to the matching rotation format. Choose the writing brief independently from the account’s warmup search list.

## Write the slides

**Default to nine slides.** Adrian describes 8–9 slides and gives this nine-slide sequence:

1. **Slide 1, the cover hook.** Name a recognizable moment or problem and make a specific promise. Draft three angles: problem, concrete payoff, and a surprising but supportable claim. Pick the one with the clearest payoff at phone size. Aim for around eight headline words and put extra context in a short subhead.
2. **Slide 2, the standalone second hook.** Assume the reader sees this first. Name the subject again in fresh language and give them a useful detail, first result, or different reason to swipe. Read each opening on its own, with the caption hidden. Each must tell the reader what they’re looking at and why they should keep going.
3. **Slides 3–8, the narrative.** Give each slide one specific point, a concrete example or action, and a visual that supports it. Sequence the points so each swipe advances the story, while keeping each slide understandable on its own. In a ranked list, reveal #1 by slide 8 or on slide 9 if the reveal itself is the close.
4. **Slide 9, the close.** Land the takeaway or give one clear action. For a lead offer, name a short keyword and exactly what the reader gets. Example: « Commente POULET et je t’envoie la recette complète pour deux. » Write and include the complete recipe or resource as the first DM. Keep any paid offer for a separate follow-up.

Use eight slides when there are five strong narrative beats. Use a shorter deck when explicitly requested or for a compact test that would otherwise repeat itself. The earlier seven-slide drafts were compact adaptations. They used the two hooks, four narrative beats, and a close.

For each body slide, write a short headline in plain language and one or two short supporting sentences. Aim for roughly 25 words of body copy as a starting point. Prefer a specific ingredient, number, mistake, or decision that the deck can substantiate. For comparisons, set the ranking criterion before picking the entries and verify relevant claims against primary sources. For a before-and-after, use real evidence or label an illustrative example.

## Design and image direction

Keep type and images as separate layers. Use 1080 × 1350 pixels (4:5) across the Instagram deck. Keep a margin of about 72 px and use a high-contrast overlay behind short, comfortably spaced text. Review at roughly 360 px wide. Choose one of the two approved treatments for a deck:

- **A · Archivo Black, upper left.** Heavy headline and left-aligned Poppins body. Use for direct hooks, comparisons, and practical steps. Give the text a soft dark gradient and keep the focal subject visible below or to the right.
- **B · Instrument Serif, upper center.** Large centered headline and centered Poppins body. Use for cooking, editorial, or lifestyle stories. Keep serif titles generous and use the sans-serif body for longer lines. Use a soft gradient behind the text.

Start with the chosen placement and move it only when the photo demands it. For example, Adrian’s bottom-third treatment works if the subject lives above it. A/B tests should change the cover copy or the visual treatment in separate rounds.

Choose an image approach:

- **Adrian-style UGC.** Default to a distinct Gemini photo for each slide when the user requests Adrian’s visual workflow. Make the scene reinforce that slide’s point, including the second hook and the close.
- **Shared portrait.** Use one user-supplied portrait across the deck when it captures the theme. Keep the crop and lighting consistent and leave the subject visible. A finished soup can anchor the entire leftovers deck.
- **Real or licensed photo and screen capture.** Use these where the slide depends on a factual visual, such as a tool interface. Record provenance and required credit. Present generated scenes as illustrations rather than evidence of real results or endorsements.

### Source a licensed image for a slide

Write a scene query, for example “weight room locker bench”. Use Wikimedia Commons, [Commonkite](https://commonkite.cybermaxtools.com/) or [Openverse image search](https://api.openverse.org/v1/). Commonkite already includes Openverse, so deduplicate by the original landing URL. Request commercial-use candidates, then check edit permissions and the original source page. Default to public domain, CC0 or CC BY when their terms fit. Inspect the thumbnail for the actual object, believable context and space for text. Save the approved asset by slide number with title, creator, landing URL, licence/version/link, credit and a note for crops or edits. Carry the credit into the published caption or credits slide. If no candidate fits, switch query or use an approved original.

For product or checklist demonstrations, another low-cost treatment is one generated cover portrait followed by screen captures from the real app or the actual resource. Make slide 2 comprehensible by itself. A recurring host uses the original approved portrait for every new generation and one chosen pose per shot. [Adria’s reference-image workflow](https://x.com/adriamatz/status/2062117744519057466)

### Make a copy-ready Gemini prompt for each slide

1. **Choose the reference set.** If a person recurs, use one user-approved portrait as the identity reference. Use an existing image as the scene and lighting reference where possible. If a reference is missing, provide a short anchor-image prompt first. Use the same approved reference files for each generation. When the person stays off-camera, use a scene or object reference that matches the deck.
2. **Write the fixed prefix.** For a recurring person, begin with one sentence fixing their appearance from the attached portrait, plus any wardrobe details that should stay the same. Follow with one sentence fixing the setting, lighting, palette, and candid phone-camera look. For a deck without a recurring person, begin with the setting and any objects that stay consistent. Repeat the prefix word for word in every full prompt. For a hands-only or object-only shot in a character-led deck, keep the prefix and tell Gemini to frame the face out.
3. **Add the slide’s shot.** In one or two sentences, specify what changes: the action, prop, and camera angle. State where the subject goes and where to leave room for the chosen text position. Ask for a 4:5 portrait photo with no embedded lettering or logos. Keep the prompt short enough to paste as one block.
4. **Deliver the assembled prompts.** Give each slide a numbered, self-contained prompt with the fixed prefix already attached. Include which references to attach and the expected filename, such as `slide-02.jpg`. Check the first two returned images together for character, scene, and crop before generating the rest. Keep variants that agree with the anchor and match the intended slide.

Example of a complete slide prompt:

> Same woman as in the attached portrait, with the same short silver hair and olive knit sweater. Same worn wood table, soft window light, muted colours, and candid phone-photo look as the kitchen reference. Show her hands squeezing lemon over a bowl of chicken and white bean soup in the lower right, with her face out of frame. Leave the upper half quiet for the title. Portrait 4:5, no lettering or logos.

## Run from a brief to a review

1. Use the requested topic and audience, infer routine defaults from context, and choose the format, visual treatment, and one CTA. Produce a working brief with `title`, `language`, `format`, `visual_style`, `caption`, `alternate_covers`, and ordered `slides`. Each slide has `role`, `headline`, `body`, `image` (a local path or asset prompt), and `alt`. Add `keyword` and `first_dm` when offering a resource.
2. Map provided images by slide number. For Adrian-style UGC, include the shared `image_prompt_prefix` in the brief and store each complete `image_prompt` on its slide. Deliver the numbered prompts before rendering when the user will generate the images manually. A shared portrait can serve as a clearly marked preview while individual assets are pending.
3. When asked to make the slides, render the brief with a local Pillow or HTML/Playwright renderer. For a new workspace, create one reusable 1080 × 1350 slide template with an edge-to-edge cover-cropped photo, a gradient layer, and a text layer matching A or B. Wrap the text, measure its bounds, and edit crowded copy before reducing type. Export numbered JPEGs in slide order. Bundle the brief, caption, alt text, credits, and lead resource with the exports. Use an available comparison frontend or create a local HTML page with aligned slide navigation and full-size downloads. The workflow can use existing repo tooling when available.
4. Open the image exports at phone width. Check both hooks independently, inspect the most text-heavy slide, verify every export is 1080 × 1350, and check that the last slide matches the actual caption and deliverable. For a cover test, preview both candidates, slide 2, and one body slide with the same photo and crop. For an approved variant, render the full deck.
