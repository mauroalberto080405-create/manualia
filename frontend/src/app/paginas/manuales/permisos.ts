import { Manual, Usuario } from '../../core/modelos';

/**
 * Misma regla que el backend (_exigir_permiso): el admin edita todo; el editor, solo
 * SUS borradores. En el frontend solo sirve para esconder botones: quien decide es la API.
 */
export function puedeModificar(manual: Manual | null, usuario: Usuario | null): boolean {
  if (!manual || !usuario) return false;
  if (usuario.rol === 'admin') return true;
  return manual.autor_id === usuario.id && manual.estado === 'borrador';
}
