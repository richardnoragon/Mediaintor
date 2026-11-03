# Expanded interaction lab — 2026-10-09

A new lab was generated on the Projects drive without modifying the previous lab. Every module retains at least five catalog/sample examples and Case 1–5 import/export/report folders. Document-inator additionally has 120 prepared history entries: 115 successful processing/copy/OCR jobs and 5 real failed jobs with subsequently repaired inputs. These cover five cases for every document operation, each native Office editor and each OCR language choice. The native editor preparation does not launch Office windows during generation.

The refreshed inventory contains 194 dialog classes/dialog-producing methods with five manual scenarios each (970 scenarios). This is a prepared checklist, not a claim that all GUI interactions, native applications, online providers or physical printing were automatically tested. Five report preferences and five independent export configurations are seeded for each module.

Validation: audit.json checks fixture counts, output existence, 5 configurations per workflow/module, and that operation input copies still match their masters. All 115 prepared successful jobs completed using actual installed processing tools. Five repaired failures retried successfully in a scratch database (retry.json). Existing cross-module import/duplicate/edit/Trash/report scenarios passed with source hashes unchanged (workflows/results.json and workflow-verification.log). Document legacy catalog tests remain useful compatibility data; DocumentJobs.sqlite is the new UI history. Reset verification restored exactly 2,751 files and retained its test backup (reset.json).

Rebuild command:

```
QT_QPA_PLATFORM=offscreen /usr/bin/python3 scripts/create_sample_lab.py /path/to/new-lab --all-interactions --reset-baseline
```

Never reuse an existing destination. The current registered lab root is recorded in reset.json. Close external Office/player/viewer windows before a user reset; those windows are independent of the Hub.
