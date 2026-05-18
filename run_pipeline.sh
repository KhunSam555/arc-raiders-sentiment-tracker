#!/bin/bash
set -e  # Exit immediately if any command fails

# Paths
PROJECT_DIR="/home/noura/Documents/meta-tracker"
VENV="$PROJECT_DIR/venv/bin/python"
LOG="$PROJECT_DIR/pipeline.log"

echo "========================================" >> $LOG
echo "Pipeline started: $(date)" >> $LOG

# Run scraper
echo "Running scraper..." >> $LOG
$VENV $PROJECT_DIR/scraper.py >> $LOG 2>&1

# Run sentiment
echo "Running sentiment..." >> $LOG
$VENV $PROJECT_DIR/sentiment.py >> $LOG 2>&1

# Run summarizer
echo "Running summarizer..." >> $LOG
$VENV $PROJECT_DIR/summarizer.py >> $LOG 2>&1

echo "Pipeline finished: $(date)" >> $LOG
echo "========================================" >> $LOG
