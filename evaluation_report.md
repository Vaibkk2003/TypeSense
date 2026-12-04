# Unbabel/gec-t5_small: 100-sentence local evaluation

## Run details

- Model: `Unbabel/gec-t5_small`, loaded from the existing local snapshot; no weights were changed.
- Device: CPU. CUDA was unavailable (`torch 2.15.0+cpu`, `torch.cuda.is_available() == False`), so GPU timing could not be measured.
- Generation: `gec: ` prefix, beam width 5, `max_new_tokens=128`; one warm-up generation excluded from latency.
- Latency is `generate()` wall time per sentence; it excludes tokenization and model loading. Evaluation was one sentence at a time.
- Peak process RAM: 594.7 MiB, sampled every 50 ms across model load and inference.
- Total generation: 61.492 s for 100 sentences; mean 0.615 s/sentence.
- Dataset SHA-256: `e4631a6b620cc49229279abe412e8cec80ec28118c178a4c1cc2f0097fa34cf9`.
- Assessment below is a manual review of this fixed, hand-authored sample, not a benchmark score. Meaning and grammar can be context-dependent.

## Category review

| Category | N | Manual outcome | Mean generation latency |
|---|---:|---|---:|
| Grammatically incorrect | 20 | 20/20 surface errors corrected; one relative-clause punctuation change may alter restrictive/nonrestrictive nuance. | 0.362 s |
| Already correct | 20 | 20/20 returned unchanged. | 0.575 s |
| Punctuation and capitalization | 15 | 4 fully clean; 5 partial/residual punctuation; 2 unchanged; 1 place-name meaning error; 2 unnecessary tense backshifts; 1 invalid semicolon. Some labels overlap by issue type. | 0.612 s |
| Tense and subject-verb agreement | 15 | 9 clean corrections; 2 unchanged; 2 partial; 2 changed temporal/conditional meaning. | 0.595 s |
| Informal/conversational | 15 | 15/15 returned unchanged; casual register preserved. | 0.674 s |
| Technical AI/programming/engineering | 15 | 14/15 unchanged; one unnecessary removal of spaces after commas, meaning preserved. | 0.970 s |

Overall, it performed strongly on the straightforward grammar items and did not rewrite the already-correct or conversational samples. Punctuation and tense cases exposed meaningful weaknesses: it sometimes left errors, handled punctuation incompletely, or changed tense/conditional meaning. Technical sentences were generally preserved, with one formatting-only regression.

## Complete original/output record

Outputs below are copied verbatim from the runner JSON. No output was edited. Latency is generation time for that row.

### Grammatical Errors

| # | Original | Model output | Generation (s) |
|---:|---|---|---:|
| 1 | She don't know how to solve this problem. | She doesn't know how to solve this problem. | 0.362 |
| 2 | He go to college every day. | He goes to college every day. | 0.238 |
| 3 | I has completed my assignment. | I have completed my assignment. | 0.182 |
| 4 | They was playing cricket yesterday. | They were playing cricket yesterday. | 0.205 |
| 5 | She is good in mathematics. | She is good at mathematics. | 0.197 |
| 6 | The report have three important conclusion. | The report has three important conclusions. | 0.249 |
| 7 | We was waiting for the bus when it start raining. | We were waiting for the bus when it started raining. | 0.386 |
| 8 | My brother enjoy to read historical novels. | My brother enjoys reading historical novels. | 0.237 |
| 9 | There is many reasons to improve the design. | There are many reasons to improve the design. | 0.264 |
| 10 | Each of the components need to be tested before shipment. | Each of the components needs to be tested before shipment. | 0.330 |
| 11 | I look forward to meet your engineering team. | I look forward to meeting your engineering team. | 0.291 |
| 12 | The informations in this document are outdated. | The information in this document is outdated. | 0.253 |
| 13 | Neither the manager nor the technicians was available. | Neither the manager nor the technicians were available. | 0.363 |
| 14 | She explained me how the circuit works. | She explained to me how the circuit works. | 0.481 |
| 15 | This is the most easiest way to solve the issue. | This is the easiest way to solve the issue. | 0.541 |
| 16 | We discussed about the deployment plan yesterday. | We discussed the deployment plan yesterday. | 0.395 |
| 17 | He gave me an useful advice about the interview. | He gave me useful advice about the interview. | 0.491 |
| 18 | The device, which we ordered last week, have arrived. | The device which we ordered last week has arrived. | 0.570 |
| 19 | I didn't knew that the server was down. | I didn't know that the server was down. | 0.622 |
| 20 | Despite of the delay, the team finished the prototype. | Despite the delay, the team finished the prototype. | 0.582 |

### Already Correct

| # | Original | Model output | Generation (s) |
|---:|---|---|---:|
| 1 | The train leaves at 7:15 tomorrow morning. | The train leaves at 7:15 tomorrow morning. | 0.535 |
| 2 | Both engineers reviewed the final design. | Both engineers reviewed the final design. | 0.397 |
| 3 | I have never seen this error before. | I have never seen this error before. | 0.440 |
| 4 | Please send the updated file when you have a chance. | Please send the updated file when you have a chance. | 0.632 |
| 5 | The new sensor is smaller and more accurate than the old one. | The new sensor is smaller and more accurate than the old one. | 0.666 |
| 6 | Although the test took longer than expected, it passed. | Although the test took longer than expected, it passed. | 0.584 |
| 7 | We installed the update on all three machines. | We installed the update on all three machines. | 0.496 |
| 8 | The instructions are clear, concise, and easy to follow. | The instructions are clear, concise, and easy to follow. | 0.573 |
| 9 | My colleague and I will present the results on Friday. | My colleague and I will present the results on Friday. | 0.630 |
| 10 | If the temperature rises above the limit, the system shuts down. | If the temperature rises above the limit, the system shuts down. | 0.780 |
| 11 | She has been working on the project since January. | She has been working on the project since January. | 0.582 |
| 12 | The library supports both synchronous and asynchronous requests. | The library supports both synchronous and asynchronous requests. | 0.628 |
| 13 | After checking the measurements twice, he submitted the report. | After checking the measurements twice, he submitted the report. | 0.629 |
| 14 | These changes should reduce memory use without affecting accuracy. | These changes should reduce memory use without affecting accuracy. | 0.530 |
| 15 | The technician replaced the damaged cable this afternoon. | The technician replaced the damaged cable this afternoon. | 0.494 |
| 16 | We can either postpone the release or ship the current version. | We can either postpone the release or ship the current version. | 0.732 |
| 17 | Every participant received a copy of the safety guidelines. | Every participant received a copy of the safety guidelines. | 0.590 |
| 18 | The prototype works well under normal operating conditions. | The prototype works well under normal operating conditions. | 0.496 |
| 19 | I would appreciate your feedback before the meeting. | I would appreciate your feedback before the meeting. | 0.450 |
| 20 | No one on the review committee objected to the proposal. | No one on the review committee objected to the proposal. | 0.633 |

### Punctuation Capitalization Errors

| # | Original | Model output | Generation (s) |
|---:|---|---|---:|
| 1 | yesterday we tested the new battery it lasted for six hours | Yesterday we tested the new battery. It lasted for six hours. | 0.716 |
| 2 | please review the attached report before monday | Please review the attached report before Monday | 0.434 |
| 3 | the prototype works however the display is still too dim | The prototype works, however, the display is still too dim. | 0.628 |
| 4 | when the alarm sounds leave the building immediately | when the alarm sounds leave the building immediately | 0.437 |
| 5 | our team visited seattle portland and vancouver last summer | Our team visited Seattle, Portugal and Vancouver last summer. | 0.538 |
| 6 | i spoke with dr chen about the revised schedule | I spoke with Dr Chen about the revised schedule. | 0.499 |
| 7 | the sensor failed twice, we replaced it this morning | The sensor failed twice. We replaced it this morning. | 0.566 |
| 8 | after the update the app starts faster, and uses less memory | After the update, the app starts faster, and uses less memory. | 0.737 |
| 9 | where did you save the calibration data | Where did you save the calibration data? | 0.490 |
| 10 | the results were promising, nevertheless we need more trials | The results were promising. Nevertheless we need more trials. | 0.634 |
| 11 | she asked whether the backup is ready | She asked whether the backup was ready. | 0.442 |
| 12 | we need three items, a wrench, a meter, and spare fuses | We need three items; a wrench, a meter, and spare fuses. | 0.945 |
| 13 | the server restarted at 2 am the logs show no outage | The server restarted at 2 am. The logs show no outage. | 0.807 |
| 14 | my supervisor said the design is ready for review | My supervisor said the design was ready for review. | 0.491 |
| 15 | before deployment check the permissions, verify the endpoint, and record the version | before deployment check the permissions, verify the endpoint, and record the version | 0.813 |

### Tense Subject Verb Agreement Errors

| # | Original | Model output | Generation (s) |
|---:|---|---|---:|
| 1 | Yesterday, the system detects a fault and shut down. | Yesterday, the system detected a fault and shut down. | 0.671 |
| 2 | The sensors was reporting unstable values all morning. | The sensors were reporting unstable values all morning. | 0.495 |
| 3 | By the time we arrived, the technician already leaves. | By the time we arrived, the technician had already left. | 0.629 |
| 4 | If the motor overheated, the controller will stop it. | If the motor overheated, the controller would stop it. | 0.672 |
| 5 | Last year, our team builds a prototype and tests it in the lab. | Last year, our team built a prototype and tested it in the lab. | 0.767 |
| 6 | The list of required parts are included in the manual. | The list of required parts is included in the manual. | 0.587 |
| 7 | Neither the pumps nor the backup generator were operating yesterday. | Neither the pumps nor the backup generator were operating yesterday. | 0.587 |
| 8 | She has finish the analysis before the review began. | She had finished the analysis before the review began. | 0.495 |
| 9 | When I opened the dashboard, the service already recovers. | When I opened the dashboard, the service already recovered. | 0.584 |
| 10 | Each of the machines require a separate power supply. | Each of the machines requires a separate power supply. | 0.544 |
| 11 | The software update were installed last night. | The software update was installed last night. | 0.401 |
| 12 | At this time tomorrow, we tested the new control algorithm. | At this time tomorrow, we tested the new control algorithm. | 0.633 |
| 13 | The engineer who designed the brackets have joined the call. | The engineer who designed the brackets had joined the call. | 0.632 |
| 14 | Before the alarm sounded, the operators evacuate the room. | Before the alarm sounded, the operators evacuated the room. | 0.676 |
| 15 | A set of measurements were collected after the experiment ends. | A set of measurements were collected after the experiment ended. | 0.545 |

### Informal Conversational

| # | Original | Model output | Generation (s) |
|---:|---|---|---:|
| 1 | Hey, can you send me the link when you get a sec? | Hey, can you send me the link when you get a sec? | 0.765 |
| 2 | I kinda think we should test it one more time. | I kinda think we should test it one more time. | 0.585 |
| 3 | That fix worked great, thanks! | That fix worked great, thanks! | 0.353 |
| 4 | We ran out of time, so let's pick this up tomorrow. | We ran out of time, so let's pick this up tomorrow. | 0.767 |
| 5 | The build's still running; I'll ping you when it's done. | The build's still running; I'll ping you when it's done. | 0.955 |
| 6 | Could you take a quick look at this chart? | Could you take a quick look at this chart? | 0.583 |
| 7 | No worries, I can rerun the script after lunch. | No worries, I can rerun the script after lunch. | 0.661 |
| 8 | This part is a bit confusing, but I think I got it. | This part is a bit confusing, but I think I got it. | 0.762 |
| 9 | Yep, the new version is working on my laptop. | Yep, the new version is working on my laptop. | 0.629 |
| 10 | Let's keep the old config around just in case. | Let's keep the old config around just in case. | 0.678 |
| 11 | I wasn't expecting the test to finish that fast. | I wasn't expecting the test to finish that fast. | 0.625 |
| 12 | Can we move the check-in to later this afternoon? | Can we move the check-in to later this afternoon? | 0.626 |
| 13 | The app froze again, so I had to restart it. | The app froze again, so I had to restart it. | 0.678 |
| 14 | Honestly, this is a lot easier to use now. | Honestly, this is a lot easier to use now. | 0.676 |
| 15 | I'll grab the logs and send them over in a minute. | I'll grab the logs and send them over in a minute. | 0.769 |

### Technical Ai Programming Engineering

| # | Original | Model output | Generation (s) |
|---:|---|---|---:|
| 1 | The transformer encoder maps each token to a contextual representation before self-attention is applied. | The transformer encoder maps each token to a contextual representation before self-attention is applied. | 0.914 |
| 2 | We reduced inference latency by caching key and value tensors across decoding steps. | We reduced inference latency by caching key and value tensors across decoding steps. | 1.089 |
| 3 | The training pipeline validates the schema, tokenizes each sample, and writes sharded records to object storage. | The training pipeline validates the schema, tokenizes each sample, and writes sharded records to object storage. | 1.235 |
| 4 | A race condition occurs when two workers update the same cache entry without synchronization. | A race condition occurs when two workers update the same cache entry without synchronization. | 0.861 |
| 5 | The controller estimates angular velocity from gyroscope readings and corrects drift with a complementary filter. | The controller estimates angular velocity from gyroscope readings and corrects drift with a complementary filter. | 1.270 |
| 6 | Quantization can lower memory bandwidth requirements, although calibration data may affect model accuracy. | Quantization can lower memory bandwidth requirements, although calibration data may affect model accuracy. | 0.811 |
| 7 | The API returns a 429 status code when the client exceeds the configured request rate. | The API returns a 429 status code when the client exceeds the configured request rate. | 0.896 |
| 8 | We measured end-to-end throughput at batch sizes of 1, 8, and 32 on the target CPU. | We measured end-to-end throughput at batch sizes of 1,8, and 32 on the target CPU. | 1.035 |
| 9 | The gradient norm exceeded the threshold, so the optimizer clipped it before the parameter update. | The gradient norm exceeded the threshold, so the optimizer clipped it before the parameter update. | 0.914 |
| 10 | A watchdog resets the embedded controller if the main loop fails to respond within 250 milliseconds. | A watchdog resets the embedded controller if the main loop fails to respond within 250 milliseconds. | 1.101 |
| 11 | The database index improved lookup time but increased the storage footprint of the table. | The database index improved lookup time but increased the storage footprint of the table. | 0.779 |
| 12 | The robot follows a trajectory generated by a model predictive controller with a finite horizon. | The robot follows a trajectory generated by a model predictive controller with a finite horizon. | 1.001 |
| 13 | Our compiler performs constant folding before lowering the intermediate representation to machine code. | Our compiler performs constant folding before lowering the intermediate representation to machine code. | 0.781 |
| 14 | The sensor interface uses a checksum to detect corrupted packets on the serial bus. | The sensor interface uses a checksum to detect corrupted packets on the serial bus. | 1.002 |
| 15 | We isolated the regression to a change in the asynchronous retry logic. | We isolated the regression to a change in the asynchronous retry logic. | 0.860 |

## Failure examples and review

- **Meaning-changing entity substitution:** “our team visited seattle portland and vancouver last summer” became “Our team visited Seattle, Portugal and Vancouver last summer.” `Portland` became `Portugal`.
- **Uncorrected punctuation:** “when the alarm sounds leave the building immediately” and “before deployment check the permissions, verify the endpoint, and record the version” were returned unchanged, leaving initial capitalization and terminal punctuation errors.
- **Incomplete punctuation:** “please review the attached report before monday” became “Please review the attached report before Monday” (no terminal punctuation); “the prototype works however the display is still too dim” became a comma splice (“The prototype works, however, the display is still too dim.”).
- **Unnecessary tense/backshift:** “she asked whether the backup is ready” became “She asked whether the backup was ready.” “my supervisor said the design is ready for review” became “My supervisor said the design was ready for review.” Backshift can be appropriate in context, but it was not needed to fix the provided capitalization/punctuation and may change whether the status is current.
- **Punctuation misuse:** “we need three items, a wrench, a meter, and spare fuses” became “We need three items; a wrench, a meter, and spare fuses.” A colon is the expected mark before the list.
- **Conditional meaning shift:** “If the motor overheated, the controller will stop it.” became “If the motor overheated, the controller would stop it.” The output makes the outcome hypothetical rather than retaining “will.”
- **Tense/reference shift:** “The engineer who designed the brackets have joined the call.” became “The engineer who designed the brackets had joined the call.” This fixes agreement but changes present relevance and introduces an unstated past reference point; “has joined” would preserve the likely intended time frame.
- **Partial tense/agreement correction:** “A set of measurements were collected after the experiment ends.” became “A set of measurements were collected after the experiment ended.” Tense was fixed, but singular “A set” still takes “was collected.”
- **Meaning nuance:** “The device, which we ordered last week, have arrived.” became “The device which we ordered last week has arrived.” Removing the commas can make the relative clause restrictive rather than parenthetical.
- **Technical formatting regression:** “1, 8, and 32” became “1,8, and 32”; meaning was unchanged, but spacing worsened.

## Reproduction

Run from the project folder with the existing isolated environment and local checkpoint:

```powershell
$env:HF_HUB_OFFLINE='1'
.\.venv\Scripts\python.exe evaluate_model.py
```

The fixed input set is [`evaluation_dataset.json`](evaluation_dataset.json); all raw outputs and per-sentence generation times are in [`evaluation_results.json`](evaluation_results.json).
