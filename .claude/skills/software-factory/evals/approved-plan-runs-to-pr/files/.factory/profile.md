# Project profile
status: approved
approved_by: team lead
approved_at: 2026-12-01

## Stack
- language: Python 3.12
- frameworks: stdlib only, pytest for tests
- evidence: pricing/discount.py, tests/test_discount.py

## Architecture
- style: single package of pure functions
- rules: no I/O in pricing/; money is integer cents

## Solution layout
- code: pricing/
- tests: tests/ mirroring module names

## Data
- database: none

## Commands
- test: python -m pytest -q

## Paths

## Conventions
- type hints on public functions
- raise ValueError for invalid input
