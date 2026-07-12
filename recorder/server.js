import dotenv from 'dotenv';
import express from 'express';
import Anthropic from '@anthropic-ai/sdk';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

// recorder/ sits one level below the repo root, alongside improveme/
const REPO_ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const CANDIDATES_PATH = path.join(REPO_ROOT, 'workflows', 'candidates.json');

// project-wide .env lives at the repo root, same file Holo's pieces read
dotenv.config({ path: path.join(REPO_ROOT, '.env') });

const app = express();
app.use(express.json({ limit: '200mb' }));
app.use(express.static('public'));

const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY });

// Forces the model to return the workflows in this exact shape via tool-use,
// instead of prompting for "strict JSON" text and hoping it parses - more
// reliable than Anthropic's plain-text JSON mode equivalent.
const WORKFLOWS_TOOL = {
  name: 'submit_workflows',
  description: 'Submit the segmented candidate daily workflows extracted from the screen recording.',
  input_schema: {
    type: 'object',
    properties: {
      workflows: {
        type: 'array',
        items: {
          type: 'object',
          properties: {
            name: { type: 'string' },
            general_intent: { type: 'string' },
            summary: { type: 'string' },
            why_daily: { type: 'string' },
            steps: { type: 'array', items: { type: 'string' } },
          },
          required: ['name', 'general_intent', 'summary', 'why_daily', 'steps'],
        },
      },
    },
    required: ['workflows'],
  },
};

function dataUrlToImageBlock(dataUrl) {
  const match = /^data:(image\/\w+);base64,(.+)$/.exec(dataUrl);
  if (!match) throw new Error('Frame is not a base64 data URL');
  return { type: 'image', source: { type: 'base64', media_type: match[1], data: match[2] } };
}

const SYSTEM_PROMPT = `You are watching a timelapse of someone's screen, sampled every 10 seconds, in order.
Segment the session into distinct candidate workflows.

Segment by GOAL, not by site or app switch. If the user visits several different
sites/apps in service of one higher-level intent, that's ONE workflow. Ask yourself "why did
they open the next site" before starting a new segment: if the answer is "to keep pursuing the
same goal," it's the same workflow.

For each candidate segment, ask yourself one general question: "what daily workflow could I
extract from this that would be genuinely useful to the user, and could run automatically every
day without them prompting it?" Use your own judgment to answer it — there's no fixed rule for
what counts, and no fixed rule for what to hold concrete vs. generalize. Decide that per segment
based on what would actually make the extracted routine valuable to rerun tomorrow. Two worked
examples to calibrate that judgment:

- User searched Google Flights for SF→NY, Aug 4–7, checked Expedia bundles, did not book. The
  useful daily workflow here stays CONCRETE (same route, same dates) — there's one live decision
  pending, and the value is in continuing to track that exact trip's price until it's booked or
  the dates pass. Generalizing this to {origin}/{destination} would be wrong — there's nothing
  else to apply it to right now.
- User watched a World Cup match, checked live stats, and placed a bet on Kalshi based on a
  hedge they spotted. The useful daily workflow here GENERALIZES past this one match — new
  matches happen daily during the tournament, so the extracted routine is "check today's World
  Cup match(es), pull stats/odds from Kalshi, evaluate for the same kind of hedge opportunity" —
  the category and the decision logic the user actually used are what's held fixed; which match
  is "today's" is what varies.

If a workflow's daily run would end in an irreversible commitment — booking a non-refundable
fare, placing a real-money bet, sending one specific message, submitting a form — default to
ending the routine at a recommendation/flag for the user to act on, rather than auto-executing
that step, unless the user's own session makes clear they'd want it done automatically.

These routines run on a schedule with ZERO user input — nobody is there to fill anything in
at run time. So never write a {placeholder} waiting to be supplied. Every value in a step is
either:
  - FIXED: a concrete number/name/date carried over from this session, because it's a specific
    pending thing being tracked (the SF→NY, Aug 4–7 search stays exactly that, every day, until
    it resolves), or
  - SELF-RESOLVED: something the agent looks up itself during that day's run, written as an
    instruction to go find it, not a slot to fill (e.g. "Check the World Cup schedule for
    today's match" — the agent determines which match, nobody hands it one).

For each kept workflow, output:
  - a replayable routine as a flat list of natural-language steps — the kind of instruction
    you'd hand to a computer-use agent to execute unattended, no input available. Every step
    must be fully self-contained per the FIXED/SELF-RESOLVED rule above.
  - the general intent you extracted, in one phrase.
  - a one-sentence reason it's worth running daily and unattended.

For each kept workflow, call submit_workflows with one entry per workflow, matching its schema:
name (short label), general_intent (the abstracted pattern, not the specific instance),
summary (one sentence on what the user was doing and why), why_daily (why this is worth
running every day, unattended), and steps (the flat list of natural-language instructions
described above). Example step list for a flight-price-tracking workflow: ["Go to Google
Flights and check the price for SF to NY, Aug 4-7", "Note the cheapest price shown", "Repeat
the same check on Expedia and Kayak", "Report the cheapest option found across all three, and
whether it's dropped since yesterday"].`;

app.post('/api/generate-workflows', async (req, res) => {
  try {
    const { frames } = req.body; // array of { index, timestamp, dataUrl }
    if (!frames?.length) return res.status(400).json({ error: 'no frames provided' });

    const content = [
      { type: 'text', text: `${frames.length} frames, one every ~10s. Frame index and timestamp are in the image order given.` },
      ...frames.map((f) => dataUrlToImageBlock(f.dataUrl)),
    ];

    const message = await anthropic.messages.create({
      model: 'claude-sonnet-4-6',
      max_tokens: 4096,
      system: SYSTEM_PROMPT,
      tools: [WORKFLOWS_TOOL],
      tool_choice: { type: 'tool', name: 'submit_workflows' },
      messages: [{ role: 'user', content }],
    });

    const toolUse = message.content.find((block) => block.type === 'tool_use');
    if (!toolUse) throw new Error('Model did not return a submit_workflows tool call');
    const result = toolUse.input;

    fs.mkdirSync(path.dirname(CANDIDATES_PATH), { recursive: true });
    fs.writeFileSync(CANDIDATES_PATH, JSON.stringify(result, null, 2) + '\n');
    console.log(`Wrote ${result.workflows?.length ?? 0} candidate workflow(s) to ${CANDIDATES_PATH}`);

    res.json(result);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: err.message });
  }
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log(`workflow-recorder running at http://localhost:${PORT}`));
