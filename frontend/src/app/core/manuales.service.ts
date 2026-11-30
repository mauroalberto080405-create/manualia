import { HttpClient, HttpEvent, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { API_URL } from './config';
import { EstadoManual, Manual, ManualResumen, Sop } from './modelos';

export interface FiltrosManuales {
  q?: string;
  estado?: EstadoManual | '';
  area?: string;
}

@Injectable({ providedIn: 'root' })
export class ManualesService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/manuales`;

  listar(filtros: FiltrosManuales = {}): Observable<ManualResumen[]> {
    let params = new HttpParams();
    for (const [clave, valor] of Object.entries(filtros)) {
      if (valor) params = params.set(clave, valor);
    }
    return this.http.get<ManualResumen[]>(this.url, { params });
  }

  obtener(id: string): Observable<Manual> {
    return this.http.get<Manual>(`${this.url}/${id}`);
  }

  crearDesdeTexto(notas: string, area: string | null): Observable<Manual> {
    return this.http.post<Manual>(`${this.url}/desde-texto`, { notas, area: area || null });
  }

  /** Sube el audio y emite eventos de progreso (para la barra) y, al final, el manual creado. */
  crearDesdeAudio(archivo: File, area: string | null): Observable<HttpEvent<Manual>> {
    const formulario = new FormData();
    formulario.append('archivo', archivo);
    if (area) formulario.append('area', area);
    return this.http.post<Manual>(`${this.url}/desde-audio`, formulario, {
      reportProgress: true,
      observe: 'events',
    });
  }

  actualizar(id: string, sop: Sop): Observable<Manual> {
    return this.http.put<Manual>(`${this.url}/${id}`, sop);
  }

  borrar(id: string): Observable<void> {
    return this.http.delete<void>(`${this.url}/${id}`);
  }

  /** Solo admin: crea/actualiza el Google Doc vía Apps Script y avisa al equipo por correo. */
  publicar(id: string): Observable<Manual> {
    return this.http.post<Manual>(`${this.url}/${id}/publicar`, {});
  }
}
