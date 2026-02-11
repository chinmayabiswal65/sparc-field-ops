import { Component, OnInit, AfterViewInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import * as L from 'leaflet';
import { ApiService } from '../../services/api.service';
import { Plot } from '../../models/models';

@Component({
  selector: 'app-map-view',
  standalone: true,
  imports: [CommonModule, MatCardModule, MatProgressSpinnerModule],
  templateUrl: './map-view.component.html',
  styleUrls: ['./map-view.component.css'],
})
export class MapViewComponent implements OnInit, AfterViewInit {
  private map!: L.Map;
  loading = signal(true);
  error = signal<string | null>(null);
  plots = signal<Plot[]>([]);

  constructor(private apiService: ApiService) {}

  ngOnInit() {
    this.loadMapState();
  }

  ngAfterViewInit() {
    this.initMap();
  }

  private initMap() {
    // Initialize map centered on India
    this.map = L.map('map').setView([20.5937, 78.9629], 5);

    // Add OpenStreetMap tiles
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '© OpenStreetMap contributors',
    }).addTo(this.map);

    // Fix for default marker icon issue in Angular
    const iconRetinaUrl =
      'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png';
    const iconUrl = 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png';
    const shadowUrl =
      'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png';
    const iconDefault = L.icon({
      iconRetinaUrl,
      iconUrl,
      shadowUrl,
      iconSize: [25, 41],
      iconAnchor: [12, 41],
      popupAnchor: [1, -34],
      tooltipAnchor: [16, -28],
      shadowSize: [41, 41],
    });
    L.Marker.prototype.options.icon = iconDefault;
  }

  private loadMapState() {
    this.apiService.getMapState().subscribe({
      next: (response) => {
        console.log('Map state loaded:', response);
        this.plots.set(response.plots);
        this.loading.set(false);

        // Wait for map to be initialized before adding markers
        setTimeout(() => {
          if (this.map) {
            this.addMarkers(response.plots);
          } else {
            console.error('Map not initialized yet');
          }
        }, 100);
      },
      error: (error) => {
        console.error('Map state error:', error);
        this.error.set('Failed to load map state: ' + error.message);
        this.loading.set(false);
      },
    });
  }

  private addMarkers(plots: Plot[]) {
    if (!this.map) {
      console.error('Map not initialized');
      return;
    }

    plots.forEach((plot) => {
      const marker = L.marker([plot.coordinates.latitude, plot.coordinates.longitude]).addTo(
        this.map,
      );

      const popupContent = this.createPopupContent(plot);
      marker.bindPopup(popupContent);
    });
  }

  private createPopupContent(plot: Plot): string {
    let content = `
      <div class="plot-popup">
        <h3>${plot.name}</h3>
        <p><strong>Region:</strong> ${plot.region}</p>
        <p><strong>Crop Type:</strong> ${plot.crop_type}</p>
        <p><strong>Hectares:</strong> ${plot.hectares} ha</p>
    `;

    if (plot.last_observation) {
      content += `
        <p><strong>Last Observation:</strong></p>
        <p class="observation-text">${plot.last_observation.observation}</p>
        <p class="timestamp">📅 ${new Date(plot.last_observation.timestamp).toLocaleString()}</p>
      `;
    } else {
      content += '<p><em>No observations yet</em></p>';
    }

    if (plot.active_recommendation) {
      content += `
        <p><strong>Active Recommendation:</strong></p>
        <p class="recommendation-title">📋 ${plot.active_recommendation.doc_title}</p>
        <p class="bullets-count">${plot.active_recommendation.bullets_count} action items</p>
      `;
    }

    content += '</div>';
    return content;
  }
}
