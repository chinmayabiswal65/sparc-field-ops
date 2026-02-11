import { Component, signal, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatButtonModule } from '@angular/material/button';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { ApiService } from '../../services/api.service';
import { FieldNoteRequest, FieldNoteResponse } from '../../models/models';
import { SopMatchesComponent } from '../sop-matches/sop-matches.component';

@Component({
  selector: 'app-field-note',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    MatCardModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatButtonModule,
    MatProgressSpinnerModule,
    SopMatchesComponent,
  ],
  templateUrl: './field-note.component.html',
  styleUrls: ['./field-note.component.css'],
})
export class FieldNoteComponent implements OnInit {
  observation = signal('');
  region = signal('');
  cropType = signal('');
  loading = signal(false);
  loadingFilters = signal(true);
  error = signal<string | null>(null);
  response = signal<FieldNoteResponse | null>(null);

  regions = signal<string[]>([]);
  cropTypes = signal<string[]>([]);

  constructor(private apiService: ApiService) {}

  ngOnInit() {
    this.loadFilters();
  }

  loadFilters() {
    this.loadingFilters.set(true);
    this.apiService.getFilters().subscribe({
      next: (filters) => {
        this.regions.set(filters.regions);
        this.cropTypes.set(filters.crop_types);
        this.loadingFilters.set(false);
      },
      error: (error) => {
        console.error('Failed to load filters:', error);
        // Fallback to default values
        this.regions.set(['India', 'North America', 'SE Asia', 'Europe', 'Africa']);
        this.cropTypes.set(['Pine plantation', 'Eucalyptus', 'Row crops', 'Orchard', 'Vineyard']);
        this.loadingFilters.set(false);
      },
    });
  }

  onSubmit() {
    if (!this.observation() || !this.region() || !this.cropType()) {
      this.error.set('Please fill in all fields');
      return;
    }

    this.loading.set(true);
    this.error.set(null);
    this.response.set(null);

    const request: FieldNoteRequest = {
      observation: this.observation(),
      region: this.region(),
      crop_type: this.cropType(),
    };

    this.apiService.submitFieldNote(request).subscribe({
      next: (response) => {
        this.response.set(response);
        this.loading.set(false);
      },
      error: (error) => {
        this.error.set('Failed to submit field note: ' + error.message);
        this.loading.set(false);
      },
    });
  }
}
