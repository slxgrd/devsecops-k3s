# devsecops-k3s

Mini-projet DevSecOps (ESGI Lyon, mastère Systèmes, réseaux et cloud computing) : une petite API d'inventaire réseau (Flask + PostgreSQL) livrée sur un cluster K3s de 3 nœuds, avec un contrôle de sécurité à chaque étape.

| Étape | Outil | Rôle |
|---|---|---|
| Code | Semgrep | Analyse statique (SAST) |
| Dépendances, secrets, manifests | Trivy | SCA, recherche de secrets, mauvaises configurations |
| Image | Trivy | Vulnérabilités de l'image, SBOM CycloneDX |
| Application lancée | OWASP ZAP | Analyse dynamique (DAST) |
| Déploiement | Argo CD | GitOps, synchronisation automatique |
| Admission | OPA Gatekeeper | Refus des pods non conformes |
| Exécution | Falco | Détection des comportements suspects |

## Organisation

- `app/` : application, tests et Dockerfile
- `k8s/` : manifests de l'application (Kustomize)
- `policies/` : politiques Gatekeeper
- `argocd/` : applications Argo CD
- `falco/` : configuration Helm de Falco
- `.github/workflows/` : pipeline

Aucun secret n'est stocké dans ce dépôt : le Secret `inventaire-secrets` est créé directement dans le cluster.
