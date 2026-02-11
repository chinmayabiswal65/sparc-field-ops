import { Component, Input, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatChipsModule } from '@angular/material/chips';
import { ApiService } from '../../services/api.service';
import { SOPMatch, RecommendationResponse } from '../../models/models';
import { RecommendationComponent } from '../recommendation/recommendation.component';

@Component({
  selector: 'app-sop-matches',
  standalone: true,
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatProgressSpinnerModule,
    MatChipsModule,
    RecommendationComponent,
  ],
  templateUrl: './sop-matches.component.html',
  styleUrls: ['./sop-matches.component.css'],
})
export class SopMatchesComponent {
  @Input() noteId!: string;
  @Input() matches: SOPMatch[] = [];

  loading = signal<string | null>(null);
  error = signal<string | null>(null);
  selectedMatch = signal<SOPMatch | null>(null);
  recommendation = signal<RecommendationResponse | null>(null);

  constructor(private apiService: ApiService) {}

  generateRecommendation(match: SOPMatch) {
    this.loading.set(match.id);
    this.error.set(null);
    this.selectedMatch.set(match);
    this.recommendation.set(null);

    this.apiService.getRecommendation(this.noteId, match.id).subscribe({
      next: (response) => {
        this.recommendation.set(response);
        this.loading.set(null);
      },
      error: (error) => {
        this.error.set('Failed to generate recommendation: ' + error.message);
        this.loading.set(null);
      },
    });
  }

  getTopMatches(): SOPMatch[] {
    return this.matches.slice(0, 5);
  }
}
