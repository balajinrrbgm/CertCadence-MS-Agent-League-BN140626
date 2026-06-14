# DP-203 Study Guide — Data Engineering on Microsoft Azure (SYNTHETIC)

> Synthetic study material for demonstration. Source ID: DOC-DP203.

## Skill Areas & Weightings
1. **Design and implement data storage** (~15–20%) — partitioning, file formats,
   serving layers (Azure Synapse, Data Lake).
2. **Develop data processing** (~40–45%) — batch processing, Spark, Azure Data
   Factory pipelines, incremental loads.
3. **Implement stream analytics** (~15–20%) — Azure Stream Analytics, windowed
   aggregates, event ingestion.
4. **Secure, monitor, and optimize data storage and processing** (~10–15%).

## Key Concepts
- **Partitioning** distributes data to improve query performance and parallelism.
- **Batch vs. stream**: batch handles large bounded datasets; stream handles
  unbounded, time-ordered events.
- **Windowing** (tumbling, hopping, sliding) groups streaming events for
  aggregation.

## Common Pitfalls
- Choosing the wrong window type for the aggregation semantics required.
- Under-partitioning large tables, leading to slow queries.
