# Agent sandbox: Hermes' own stock sandbox image (so all three agents run tools in the same environment) + the agent CLIs.
FROM nousresearch/hermes-sandbox:desktop
RUN npm install -g @openai/codex@0.179.0 @anthropic-ai/claude-code@2.1.319 && npm cache clean --force
