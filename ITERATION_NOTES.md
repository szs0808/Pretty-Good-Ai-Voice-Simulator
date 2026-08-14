# Iteration Notes

## Calibration: new-patient scheduling

### What happened

The first successful end-to-end calibration call completed a new-patient scheduling flow with 59 transcript events and both sides recorded. The patient simulator provided a first and last name, requested a Tuesday or Thursday morning appointment, selected a Tuesday 9:00 a.m. appointment, asked about new-patient paperwork, and ended the conversation naturally.

### What early attempts taught me

1. Twilio rejected an unverified caller ID before it ever placed a call. I corrected the configuration to use the Twilio-owned caller number.
2. The Mac Python installation initially could not verify OpenAI's TLS certificate. I made the WebSocket bridge explicitly use the `certifi` CA bundle.
3. The Realtime protocol emits `response.output_audio.*` events. I updated the relay to support those current events, while keeping compatibility with earlier event names.
4. The simulator reacted to the practice's recorded language-menu prompt before the patient conversation began. I updated the patient instructions to remain silent during recording disclosures, language menus, and other automated setup prompts.

### Why this matters

The assessment prioritizes natural voice interaction. These changes were based on real call evidence, not hypothetical tuning: they prevent an awkward early interruption and make the media bridge more reliable for the remaining scenarios.
