# Rules
- Test only apps we own, in an isolated environment. Give attack agents no route to the internet except the model API.
- Defend only our own server. No code that runs on or reaches into an attacker's machine.
- Never commit API keys or `SITE_SEED`.
- This adds a layer. It does not replace patching, authentication or a firewall.
- Research prototype: do not put it in front of a real site yet.
