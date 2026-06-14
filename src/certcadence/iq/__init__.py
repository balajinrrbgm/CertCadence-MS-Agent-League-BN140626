"""Microsoft IQ integration layers.

Three distinct intelligence layers, each cleanly separated:

* :mod:`foundry_iq`  — grounded, cited knowledge retrieval (agentic).
* :mod:`work_iq`     — work-context signals that shape scheduling & engagement.
* :mod:`fabric_iq`   — semantic ontology reasoning over business concepts.

Each layer runs offline against synthetic data and upgrades to its live Azure
service when configured.
"""
