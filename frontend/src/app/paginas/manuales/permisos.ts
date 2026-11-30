import { Manual, Usuario } from '../../core/modelos';

/**
 * Misma regla que el backend (_exigir_permiso): el admin edita todo; el editor, solo
 * SUS borradores. En el frontend solo sirve para esconder botones: quien decide es la API.
 */
/** Publicar tiene efectos fuera de la app (Doc en Drive + correo al equipo): se pide confirmación. */
export function mensajeConfirmarPublicacion(titulo: string, yaPublicado: boolean): string {
  return yaPublicado
    ? `¿Volver a publicar "${titulo}"? Se actualizará el Google Doc y se avisará al equipo por correo.`
    : `¿Publicar "${titulo}"? Se creará un Google Doc en Drive y se enviará un correo al equipo.`;
}

export function puedeModificar(manual: Manual | null, usuario: Usuario | null): boolean {
  if (!manual || !usuario) return false;
  if (usuario.rol === 'admin') return true;
  return manual.autor_id === usuario.id && manual.estado === 'borrador';
}
