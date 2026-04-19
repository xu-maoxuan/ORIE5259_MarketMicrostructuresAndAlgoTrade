# Project Plan

## Overview

- Goal: The goal of this project is to build smart trading algorithms that buy and sell 4 big stocks (AMZN, GOOG, INTC, MSFT), trading exactly 1 share per minute for each stock. The buy algorithm aims to minimize the average purchase price, and the sell algorithm aims to maximize the average sale price. 

- Benchmark: The standard TWAP benchmark also trades exactly 1 share per minute, executing each trade exactly at the beginning of each minute without adapting to market conditions.

- Idea: We use high-frequency limit order book data, which provides the top 5 price levels and corresponding sizes along with order updates, to extract short-term market signals such as bid-ask spreads, order imbalances, changes in depth, rapid price movements, and recent trading activity. Unlike TWAP, our algorithms can choose the best timing within each minute based on the current market. Strategies can be stock-specific, cross-stock, adaptive, or hybrid, combining different signals and models.

- Evaluate: Performance is tested on separate out-of-sample data, looking at average buy/sell prices, improvement over TWAP, and results per stock and overall. The main aim is to see if using order book info can consistently beat TWAP.

## Milestone 1 Presentation: idea generation and rapid testing

### Requirements for presentation

- Presentation: 12-min talk + 3-min Q&A

- Present 5-6 initial ideas very briefly and then focus on 1-3 strong ideas

- Clearly summarize core intuition, features/signals, model type & execution logic, and show preliminary performance plots

- Report: 2-page (max) bullet-point summary with plots (static compact version of slides)

### Objective for presentation

- Start broad with 5-6 high-level execution strategy ideas / signals

- Quickly test, refine and filter to the strongest 1-3 and present preliminary performance

- Focus first on breadth and creativity, then on depth and promising strategies.

- No finalized algorithm implementation needed yet – goal is exploration, learning, and prioritization.

### Phases for presentations

#### Phase 1: Idea Generation (Top-Down)

- Resources: SSRN, arXiv, Quantpedia, GitHub, Reddit, intuition, creativity

- Think about the big picture, break ideas into concrete components
 
- For each idea, decide on core intuition, potential features/signals, high-level model types

- Iteratively refine ideas (v1 → v2 → …).

- Explore breadth; related ideas can be grouped to be studied together

#### Phase 2: Rapid Testing and Development 

- Quickly implement your ideas from Phase 1

- Construct key features/signals; test different models

- onduct preliminary backtests and compare against TWAP benchmark

- Keep strongest 1–3 ideas; drop weak ideas

- Refine strong ideas: improve features/signals, model considerations, execution logic, and adjust key parameters

- Present preliminary performance with clean tables and well-labelled plots.


