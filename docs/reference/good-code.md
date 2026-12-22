# What good code looks like

**Proposed defaults, to be worked through in the code architecture step.** A project's established stack wins over these.

| A good codebase | Status |
|---|---|
| Starts with one command, in Docker | Proposed |
| Uses React and TypeScript, Node and TypeScript, PostgreSQL with Prisma, and Terraform | Carried over from the previous version |
| Keeps business rules apart from input and output, only where there is a real edge | Proposed |
| Has tests that match the acceptance criteria, named in plain words | Proposed |
| Changes in pieces that each work on their own and can be reverted | Proposed |
| Stays as one service until a part has to deploy on its own | Proposed, open for discussion |
