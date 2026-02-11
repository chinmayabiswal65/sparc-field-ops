import { Routes } from '@angular/router';
import { FieldNoteComponent } from './components/field-note/field-note.component';
import { MapViewComponent } from './components/map-view/map-view.component';

export const routes: Routes = [
  { path: '', component: FieldNoteComponent },
  { path: 'map', component: MapViewComponent },
  { path: '**', redirectTo: '' },
];
