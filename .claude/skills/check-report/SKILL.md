---
description: Check that a month's report adds up, by totalling the CSV a second way. Use when someone asks whether a report or a total is right.
argument-hint: YYYY-MM
allowed-tools: Bash(python3 -m expenses *) Bash(python3 -c *)
---
Check that the report for the month $ARGUMENTS adds up, using the sample data.

0. The app only takes months as YYYY-MM. If you were given a month name such as
   "October", find its YYYY-MM in data/sample.csv first.
1. Run `python3 -m expenses --file data/sample.csv report --month YYYY-MM`.
2. Total the same month a second, independent way: a short `python3 -c` script that
   reads data/sample.csv with the csv module and adds up the amounts whose date
   starts with the month. Don't import anything from the expenses package.
3. Compare the report's ALL SPENDING line (or TOTAL, if there is no budget table)
   with your total.
4. Answer with MATCH or MISMATCH, both numbers, and the script you used.
   Don't change any files.
