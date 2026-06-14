"""CertCadence — a multi-agent enterprise certification-readiness orchestrator.

Built for the Microsoft Agents League "Reasoning Agents" track. Combines five
specialised agents (Learning Path Curator, Study Plan Generator, Engagement,
Assessment, Manager Insights) coordinated by a Planner→Executor→Critic loop, and
grounded by three Microsoft IQ layers (Foundry IQ, Work IQ, Fabric IQ).

The package runs fully offline (deterministic reasoning + local synthetic
knowledge) and transparently upgrades to live Microsoft Foundry when configured.
"""

__version__ = "1.0.0"
