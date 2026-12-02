# Changelog

## 0.1.0 — 2026-12-01

Implementação inicial do ciclo de estudos do ObsIA:

- Frontend React/TypeScript em português, tema escuro, navegação recolhível, provas, histórico, conceitos, fontes e configurações.
- FastAPI local com token efêmero, restrição de origem e escuta exclusiva no loopback.
- SQLite com migrações, transações, backups e preservação do histórico.
- Indexação Markdown somente leitura, hashes, detecção de movimentos, exclusões e notas indisponíveis.
- Conceitos candidatos extraídos localmente e revisáveis pelo estudante.
- Adaptador de IA configurável por HTTPS, consentimento, cofre Secret Service, contrato estruturado, verificação de evidência e revisão adicional.
- Prova diária de dez questões, rascunhos persistentes, correção local, denúncias e estimativas transparentes de domínio.
- Estrutura Tauri 2, scripts de sidecar e empacotamento Debian.
- Testes automatizados do ciclo e da interface; protótipo de sidecar executado.

Pendente de homologação: build/janela Tauri e `.deb`, provedor real, cofre real e qualidade pedagógica. Detalhes em `docs/VALIDACAO.md`.
