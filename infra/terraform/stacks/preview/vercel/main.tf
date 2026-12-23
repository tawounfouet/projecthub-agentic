# Aperçus de pull request (repris de LearnHub, ADR-003) : un projet Vercel et un projet
# Neon dédiés. Chaque PR y reçoit une branche Neon et un déploiement, créés et supprimés par le
# workflow Aperçu (.github/workflows/preview.yml). Rien ici ne
# sert à la recette, à la production ni à la bascule entre fournisseurs. Pas de CAPTCHA : les
# aperçus sont réservés à l'équipe Vercel.

# Pas de dépôt Git relié : c'est GitHub Actions qui déploie, après les migrations.
resource "vercel_project" "preview" {
  name = "projecthub-preview"
  # Région des fonctions (fra1) : fixée par vercel.preview.json, avec le reste du déploiement.

  # Aperçus réservés aux membres de l'équipe Vercel ; le workflow passe par le jeton de
  # contournement pour l'automatisation (en-tête x-vercel-protection-bypass).
  vercel_authentication = {
    deployment_type = "standard_protection"
  }
  protection_bypass_for_automation = true
}

# Base des aperçus : la branche principale sert de parent à une branche par PR.
resource "neon_project" "preview" {
  name       = "projecthub-preview"
  org_id     = var.neon_org_id
  region_id  = var.neon_region
  pg_version = 17

  history_retention_seconds = 21600

  branch {
    name          = "main"
    database_name = "projecthub"
    role_name     = "projecthub"
  }
}

locals {
  # Réglages communs à tous les aperçus. PROJECTHUB_DATABASE_URL est propre à chaque déploiement
  # (branche Neon de la PR) : le workflow la passe à « vercel deploy ». Les liens des e-mails
  # pointent vers l'adresse Vercel du déploiement (settings.py).
  settings = {
    PROJECTHUB_ENVIRONMENT        = "preview"
    PROJECTHUB_DATABASE_NULL_POOL = "true"
    PROJECTHUB_EMAIL_BACKEND      = "resend"
    PROJECTHUB_EMAIL_FROM         = var.mail_from
    PROJECTHUB_EMAIL_REDIRECT_TO  = var.mail_redirect_to
    PROJECTHUB_EMAIL_INLINE       = "true"
  }
}

resource "vercel_project_environment_variable" "settings" {
  for_each = local.settings

  project_id = vercel_project.preview.id
  key        = each.key
  value      = each.value
  target     = ["preview"]
  sensitive  = false
}

resource "vercel_project_environment_variable" "resend_api_key" {
  project_id = vercel_project.preview.id
  key        = "PROJECTHUB_RESEND_API_KEY"
  value      = var.resend_api_key
  target     = ["preview"]
  sensitive  = true
}
