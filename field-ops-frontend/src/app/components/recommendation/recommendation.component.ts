import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatChipsModule } from '@angular/material/chips';
import { MatDividerModule } from '@angular/material/divider';
import { RecommendationResponse } from '../../models/models';

@Component({
  selector: 'app-recommendation',
  standalone: true,
  imports: [CommonModule, MatCardModule, MatChipsModule, MatDividerModule],
  templateUrl: './recommendation.component.html',
  styleUrls: ['./recommendation.component.css'],
})
export class RecommendationComponent {
  @Input() recommendation!: RecommendationResponse;
  @Input() matchTitle?: string;
}
