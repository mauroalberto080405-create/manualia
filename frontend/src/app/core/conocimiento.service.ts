import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { API_URL } from './config';
import { RespuestaPregunta } from './modelos';

@Injectable({ providedIn: 'root' })
export class ConocimientoService {
  private readonly http = inject(HttpClient);

  /** Pregunta a la base de conocimiento: responde solo con manuales publicados y los cita. */
  preguntar(pregunta: string): Observable<RespuestaPregunta> {
    return this.http.post<RespuestaPregunta>(`${API_URL}/preguntar`, { pregunta });
  }
}
