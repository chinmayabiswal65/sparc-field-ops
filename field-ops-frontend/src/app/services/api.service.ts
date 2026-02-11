import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import {
  FieldNoteRequest,
  FieldNoteResponse,
  RecommendationResponse,
  MapStateResponse,
  SOPListResponse,
  FiltersAvailable,
} from '../models/models';

@Injectable({
  providedIn: 'root',
})
export class ApiService {
  private baseUrl = 'http://localhost:8000';

  constructor(private http: HttpClient) {}

  submitFieldNote(request: FieldNoteRequest): Observable<FieldNoteResponse> {
    return this.http.post<FieldNoteResponse>(`${this.baseUrl}/field-note`, request);
  }

  getRecommendation(noteId: string, docId: string): Observable<RecommendationResponse> {
    const params = new HttpParams().set('note_id', noteId).set('doc_id', docId);
    return this.http.get<any>(`${this.baseUrl}/recommendation`, { params }).pipe(
      map((response) => {
        // Transform backend response to match frontend model
        return {
          recommendation_bullets: response.bullets.map((b: any) => b.text),
          citations: response.citations.map((c: any) => ({
            text_quoted: c.quoted_text,
            char_range: c.source_char_range as [number, number],
          })),
          fallback_used: response.fallback_used,
        };
      }),
    );
  }

  getSOPs(): Observable<SOPListResponse> {
    return this.http.get<SOPListResponse>(`${this.baseUrl}/sops`);
  }

  getFilters(): Observable<FiltersAvailable> {
    return this.http
      .get<SOPListResponse>(`${this.baseUrl}/sops?limit=1`)
      .pipe(map((response) => response.filters_available));
  }

  getMapState(plotId?: string): Observable<MapStateResponse> {
    let params = new HttpParams();
    if (plotId) {
      params = params.set('plot_id', plotId);
    }
    return this.http.get<MapStateResponse>(`${this.baseUrl}/map-state`, { params });
  }
}
