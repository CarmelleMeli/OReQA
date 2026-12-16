#!/bin/bash
python src/my_wiki.py \
  --dataset wildgraphbench \
  --max_length 4096 \
  --temperature_exploration 0.4 \
  --temperature_reasoning 0 \
  --width 3 \
  --depth 3 \
  --remove_unnecessary_rel True \
  --LLM_type openai/gpt-5.6-luna \
  --num_retain_entity 5 \
  --prune_tools llm \
  --addr_list baselines/ToG/ToG/server_urls.txt
