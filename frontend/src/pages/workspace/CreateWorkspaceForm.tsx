import { useState } from "react";
import { useNavigate } from "react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Field, FormError } from "@/components/common/Form";
import { applyApiError } from "@/components/common/forms";
import { useCreateWorkspace } from "@/hooks/workspaces";
import { SLUG_PATTERN, slugify } from "@/lib/slug";

const schema = z.object({
  name: z.string().trim().min(1, "Indiquez le nom de l'espace.").max(80, "Au plus 80 caractères."),
  slug: z
    .string()
    .trim()
    .regex(
      SLUG_PATTERN,
      "3 à 48 caractères : minuscules, chiffres et tirets, sans tiret au début ni à la fin.",
    ),
});
type Values = z.infer<typeof schema>;

/** Création d'un espace (E02) : le créateur en devient propriétaire ; l'identifiant est proposé à
 * partir du nom et reste modifiable. */
export function CreateWorkspaceForm({ onCreated }: { onCreated?: () => void }) {
  const navigate = useNavigate();
  const create = useCreateWorkspace();
  const [slugEdited, setSlugEdited] = useState(false);
  const [formError, setFormError] = useState<unknown>(null);
  const {
    register,
    handleSubmit,
    setError,
    setValue,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { name: "", slug: "" } });

  const nameField = register("name", {
    onChange: (event) => {
      if (!slugEdited) setValue("slug", slugify(event.target.value));
    },
  });
  const slugField = register("slug", { onChange: () => setSlugEdited(true) });

  const onSubmit = handleSubmit(async (values) => {
    setFormError(null);
    try {
      const workspace = await create.mutateAsync(values);
      toast.success(`Espace « ${workspace.name} » créé. Vous en êtes le propriétaire.`);
      onCreated?.();
      navigate(`/w/${workspace.slug}`);
    } catch (error) {
      setFormError(applyApiError(error, setError, ["name", "slug"]));
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-4">
      <FormError error={formError} />
      <Field
        id="workspace-name"
        label="Nom de l'espace"
        placeholder="Par exemple : WebTech Solutions"
        error={errors.name?.message}
        {...nameField}
      />
      <Field
        id="workspace-slug"
        label="Identifiant"
        hint={`Utilisé dans les adresses : /w/${watch("slug") || "identifiant"}`}
        error={errors.slug?.message}
        {...slugField}
      />
      <Button type="submit" disabled={isSubmitting}>
        {isSubmitting && <Loader2 className="animate-spin" aria-hidden="true" />}
        Créer l'espace
      </Button>
    </form>
  );
}
