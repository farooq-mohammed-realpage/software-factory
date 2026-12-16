# Project profile
status: approved
approved_by: team lead
approved_at: 2026-12-01

## Stack
- language: Python 3.12
- frameworks: stdlib only
- evidence: billing/invoices.py

## Architecture
- style: single package, pure functions over dataclasses
- rules: no I/O inside billing/ functions; callers pass data in

## Solution layout
- code: billing/
- tests: tests/ (pytest)

## Data
- database: none in this repo

## Commands
- test: python -m pytest -q

## Paths

## Conventions
- amounts are integer cents, never floats
