"""
Data Integration Module
Combines otolith predictions with taxonomy, eDNA, morphology, and environmental data
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
import json
import sqlite3
from Bio import SeqIO
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord


class DataIntegrationPipeline:
    """Integrates multiple data sources for comprehensive species information"""
    
    def __init__(self, 
                 taxonomy_path: str,
                 edna_path: str,
                 otolith_metadata_path: str,
                 life_history_path: str,
                 oceanographic_path: str,
                 db_path: str = "otolith_integrated.db"):
        
        self.taxonomy_path = taxonomy_path
        self.edna_path = edna_path
        self.otolith_metadata_path = otolith_metadata_path
        self.life_history_path = life_history_path
        self.oceanographic_path = oceanographic_path
        self.db_path = db_path
        
        self.conn = None
    
    def create_database(self):
        """Create SQLite database with integrated schema"""
        
        print("Creating integrated database...")
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()
        
        # Species master table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS species (
            species_id INTEGER PRIMARY KEY AUTOINCREMENT,
            scientific_name TEXT UNIQUE NOT NULL,
            common_name TEXT,
            otolith_id TEXT,
            family TEXT,
            genus TEXT,
            species TEXT
        )
        """)
        
        # Taxonomy table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS taxonomy (
            taxonomy_id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id INTEGER,
            kingdom TEXT,
            phylum TEXT,
            class TEXT,
            order_name TEXT,
            family TEXT,
            genus TEXT,
            species TEXT,
            authority TEXT,
            FOREIGN KEY (species_id) REFERENCES species(species_id)
        )
        """)
        
        # eDNA sequences table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS edna_sequences (
            sequence_id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id INTEGER,
            sequence_header TEXT,
            sequence TEXT,
            sequence_length INTEGER,
            gc_content REAL,
            amplicon_type TEXT,
            FOREIGN KEY (species_id) REFERENCES species(species_id)
        )
        """)
        
        # Morphology table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS morphology (
            morphology_id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id INTEGER,
            max_length_cm REAL,
            weight_kg REAL,
            body_shape TEXT,
            otolith_characteristics TEXT,
            FOREIGN KEY (species_id) REFERENCES species(species_id)
        )
        """)
        
        # Life history table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS life_history (
            life_history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id INTEGER,
            habitat_type TEXT,
            depth_min_m REAL,
            depth_max_m REAL,
            trophic_level TEXT,
            life_stage TEXT,
            distribution TEXT,
            sex TEXT,
            fisheries_importance TEXT,
            iucn_status TEXT,
            FOREIGN KEY (species_id) REFERENCES species(species_id)
        )
        """)
        
        # Environmental preferences table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS environmental_data (
            env_id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id INTEGER,
            water_body TEXT,
            locality TEXT,
            latitude REAL,
            longitude REAL,
            collection_depth_m REAL,
            station_depth_m REAL,
            temperature_min REAL,
            temperature_max REAL,
            salinity_min REAL,
            salinity_max REAL,
            FOREIGN KEY (species_id) REFERENCES species(species_id)
        )
        """)
        
        # Collection events table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS collection_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id INTEGER,
            project_code TEXT,
            station_id TEXT,
            platform TEXT,
            collection_method TEXT,
            collection_date TEXT,
            submitted_by TEXT,
            FOREIGN KEY (species_id) REFERENCES species(species_id)
        )
        """)
        
        # Otolith images table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS otolith_images (
            image_id INTEGER PRIMARY KEY AUTOINCREMENT,
            species_id INTEGER,
            otolith_id TEXT UNIQUE,
            image_url TEXT,
            detail_url TEXT,
            FOREIGN KEY (species_id) REFERENCES species(species_id)
        )
        """)
        
        self.conn.commit()
        print("✓ Database schema created")
    
    def load_otolith_metadata(self):
        """Load and process otolith metadata from IndOBIS"""
        
        print("Loading otolith metadata...")
        df = pd.read_csv(self.otolith_metadata_path)
        
        cursor = self.conn.cursor()
        
        for idx, row in df.iterrows():
            # Insert species
            cursor.execute("""
            INSERT OR IGNORE INTO species (scientific_name, otolith_id, family)
            VALUES (?, ?, ?)
            """, (row['scientific_name'], row['otolithID'], row['family']))
            
            # Get species_id
            cursor.execute("SELECT species_id FROM species WHERE scientific_name = ?", 
                          (row['scientific_name'],))
            species_id = cursor.fetchone()[0]
            
            # Insert life history
            cursor.execute("""
            INSERT INTO life_history (
                species_id, habitat_type, life_stage, sex
            ) VALUES (?, ?, ?, ?)
            """, (species_id, row.get('Habitat'), row.get('Life stage'), row.get('Sex')))
            
            # Insert environmental data
            cursor.execute("""
            INSERT INTO environmental_data (
                species_id, water_body, locality, latitude, longitude,
                collection_depth_m, station_depth_m
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                species_id,
                row.get('waterBody'),
                row.get('Locality'),
                row.get('decimalLatitude'),
                row.get('decimalLongitude'),
                row.get('Collection Depth (in mts)'),
                row.get('Station Depth (in mts)')
            ))
            
            # Insert collection event
            cursor.execute("""
            INSERT INTO collection_events (
                species_id, project_code, station_id, platform,
                collection_method, collection_date, submitted_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                species_id,
                row.get('projectCode'),
                row.get('Station ID'),
                row.get('Platform'),
                row.get('Collection Method'),
                row.get('Collection Date'),
                row.get('submittedBy')
            ))
            
            # Insert otolith image
            cursor.execute("""
            INSERT OR IGNORE INTO otolith_images (
                species_id, otolith_id, image_url, detail_url
            ) VALUES (?, ?, ?, ?)
            """, (
                species_id,
                row['otolithID'],
                row.get('image_url'),
                row.get('detail_url')
            ))
        
        self.conn.commit()
        print(f"✓ Loaded {len(df)} otolith records")
    
    def load_taxonomy_data(self):
        """Load taxonomy data from WORMS"""
        
        print("Loading taxonomy data...")
        df = pd.read_csv(self.taxonomy_path)
        
        cursor = self.conn.cursor()
        
        for idx, row in df.iterrows():
            scientific_name = row.get('Scientific Name')
            
            # Check if species exists
            cursor.execute("SELECT species_id FROM species WHERE scientific_name = ?",
                          (scientific_name,))
            result = cursor.fetchone()
            
            if result:
                species_id = result[0]
                
                # Insert taxonomy
                cursor.execute("""
                INSERT INTO taxonomy (
                    species_id, kingdom, phylum, class, order_name,
                    family, genus, species, authority
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    species_id,
                    row.get('Kingdom'),
                    row.get('Phylum'),
                    row.get('Class'),
                    row.get('Order'),
                    row.get('Family'),
                    row.get('Genus'),
                    row.get('Species'),
                    row.get('Authority (Year)')
                ))
                
                # Update species table
                cursor.execute("""
                UPDATE species 
                SET common_name = ?, genus = ?, species = ?
                WHERE species_id = ?
                """, (
                    row.get('Common Name'),
                    row.get('Genus'),
                    row.get('Species'),
                    species_id
                ))
                
                # Update life history with additional data
                cursor.execute("""
                UPDATE life_history
                SET trophic_level = ?, fisheries_importance = ?, 
                    iucn_status = ?, distribution = ?
                WHERE species_id = ?
                """, (
                    row.get('Trophic Level'),
                    row.get('Fisheries Importance'),
                    row.get('IUCN Status'),
                    row.get('Distribution'),
                    species_id
                ))
                
                # Update morphology
                cursor.execute("""
                INSERT OR REPLACE INTO morphology (
                    species_id, max_length_cm
                ) VALUES (?, ?)
                """, (species_id, row.get('Max Length (cm)')))
        
        self.conn.commit()
        print(f"✓ Loaded taxonomy for {len(df)} species")
    
    def load_edna_sequences(self):
        """Load eDNA sequences from FASTA file"""
        
        print("Loading eDNA sequences...")
        
        cursor = self.conn.cursor()
        sequence_count = 0
        
        try:
            for record in SeqIO.parse(self.edna_path, "fasta"):
                # Extract species name from header (assuming format: >species_name|...)
                header = record.description
                parts = header.split('|')
                
                # Try to match with existing species
                for part in parts:
                    cursor.execute(
                        "SELECT species_id FROM species WHERE scientific_name LIKE ?",
                        (f"%{part}%",)
                    )
                    result = cursor.fetchone()
                    
                    if result:
                        species_id = result[0]
                        sequence = str(record.seq)
                        
                        # Calculate GC content
                        gc_count = sequence.count('G') + sequence.count('C')
                        gc_content = gc_count / len(sequence) if len(sequence) > 0 else 0
                        
                        # Insert sequence
                        cursor.execute("""
                        INSERT INTO edna_sequences (
                            species_id, sequence_header, sequence,
                            sequence_length, gc_content
                        ) VALUES (?, ?, ?, ?, ?)
                        """, (
                            species_id,
                            header,
                            sequence,
                            len(sequence),
                            gc_content
                        ))
                        
                        sequence_count += 1
                        break
            
            self.conn.commit()
            print(f"✓ Loaded {sequence_count} eDNA sequences")
        
        except Exception as e:
            print(f"Warning: Error loading eDNA sequences: {e}")
    
    def build_integrated_database(self):
        """Build complete integrated database"""
        
        print("\n" + "="*60)
        print("Building Integrated Database")
        print("="*60 + "\n")
        
        self.create_database()
        self.load_otolith_metadata()
        self.load_taxonomy_data()
        self.load_edna_sequences()
        
        # Create indices for faster queries
        print("Creating database indices...")
        cursor = self.conn.cursor()
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_species_name ON species(scientific_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_otolith_id ON species(otolith_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_taxonomy_species ON taxonomy(species_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_edna_species ON edna_sequences(species_id)")
        
        self.conn.commit()
        print("✓ Database indices created")
        
        # Print statistics
        self.print_database_statistics()
        
        print("\n" + "="*60)
        print("Database Build Complete!")
        print("="*60 + "\n")
    
    def print_database_statistics(self):
        """Print database statistics"""
        
        cursor = self.conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM species")
        species_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM taxonomy")
        taxonomy_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM edna_sequences")
        edna_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM life_history")
        life_history_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM environmental_data")
        env_count = cursor.fetchone()[0]
        
        print("\nDatabase Statistics:")
        print(f"  Species: {species_count}")
        print(f"  Taxonomy records: {taxonomy_count}")
        print(f"  eDNA sequences: {edna_count}")
        print(f"  Life history records: {life_history_count}")
        print(f"  Environmental records: {env_count}")
    
    def get_species_info(self, scientific_name: str) -> Dict:
        """Retrieve comprehensive information for a species"""
        
        cursor = self.conn.cursor()
        
        # Get species ID
        cursor.execute("SELECT species_id FROM species WHERE scientific_name = ?",
                      (scientific_name,))
        result = cursor.fetchone()
        
        if not result:
            return {"error": "Species not found"}
        
        species_id = result[0]
        
        # Build comprehensive result
        result = {
            'species_identification': self._get_species_basic(species_id),
            'taxonomy': self._get_taxonomy(species_id),
            'edna_sequences': self._get_edna_sequences(species_id),
            'morphology': self._get_morphology(species_id),
            'life_history': self._get_life_history(species_id),
            'environmental': self._get_environmental_data(species_id),
            'collection_events': self._get_collection_events(species_id),
            'otolith_images': self._get_otolith_images(species_id)
        }
        
        return result
    
    def _get_species_basic(self, species_id: int) -> Dict:
        """Get basic species information"""
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT scientific_name, common_name, otolith_id, family, genus, species
        FROM species WHERE species_id = ?
        """, (species_id,))
        
        row = cursor.fetchone()
        if row:
            return {
                'scientific_name': row[0],
                'common_name': row[1],
                'otolith_id': row[2],
                'family': row[3],
                'genus': row[4],
                'species': row[5]
            }
        return {}
    
    def _get_taxonomy(self, species_id: int) -> Dict:
        """Get taxonomic hierarchy"""
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT kingdom, phylum, class, order_name, family, genus, species, authority
        FROM taxonomy WHERE species_id = ?
        """, (species_id,))
        
        row = cursor.fetchone()
        if row:
            return {
                'kingdom': row[0],
                'phylum': row[1],
                'class': row[2],
                'order': row[3],
                'family': row[4],
                'genus': row[5],
                'species': row[6],
                'authority': row[7]
            }
        return {}
    
    def _get_edna_sequences(self, species_id: int) -> List[Dict]:
        """Get eDNA sequences"""
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT sequence_header, sequence, sequence_length, gc_content, amplicon_type
        FROM edna_sequences WHERE species_id = ?
        """, (species_id,))
        
        sequences = []
        for row in cursor.fetchall():
            sequences.append({
                'header': row[0],
                'sequence': row[1],
                'length': row[2],
                'gc_content': row[3],
                'amplicon_type': row[4]
            })
        
        return sequences
    
    def _get_morphology(self, species_id: int) -> Dict:
        """Get morphological data"""
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT max_length_cm, weight_kg, body_shape, otolith_characteristics
        FROM morphology WHERE species_id = ?
        """, (species_id,))
        
        row = cursor.fetchone()
        if row:
            return {
                'max_length_cm': row[0],
                'weight_kg': row[1],
                'body_shape': row[2],
                'otolith_characteristics': row[3]
            }
        return {}
    
    def _get_life_history(self, species_id: int) -> Dict:
        """Get life history traits"""
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT habitat_type, depth_min_m, depth_max_m, trophic_level,
               life_stage, distribution, sex, fisheries_importance, iucn_status
        FROM life_history WHERE species_id = ?
        """, (species_id,))
        
        row = cursor.fetchone()
        if row:
            return {
                'habitat_type': row[0],
                'depth_min_m': row[1],
                'depth_max_m': row[2],
                'trophic_level': row[3],
                'life_stage': row[4],
                'distribution': row[5],
                'sex': row[6],
                'fisheries_importance': row[7],
                'iucn_status': row[8]
            }
        return {}
    
    def _get_environmental_data(self, species_id: int) -> List[Dict]:
        """Get environmental preferences"""
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT water_body, locality, latitude, longitude,
               collection_depth_m, station_depth_m,
               temperature_min, temperature_max,
               salinity_min, salinity_max
        FROM environmental_data WHERE species_id = ?
        """, (species_id,))
        
        data = []
        for row in cursor.fetchall():
            data.append({
                'water_body': row[0],
                'locality': row[1],
                'latitude': row[2],
                'longitude': row[3],
                'collection_depth_m': row[4],
                'station_depth_m': row[5],
                'temperature_min': row[6],
                'temperature_max': row[7],
                'salinity_min': row[8],
                'salinity_max': row[9]
            })
        
        return data
    
    def _get_collection_events(self, species_id: int) -> List[Dict]:
        """Get collection event information"""
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT project_code, station_id, platform, collection_method,
               collection_date, submitted_by
        FROM collection_events WHERE species_id = ?
        """, (species_id,))
        
        events = []
        for row in cursor.fetchall():
            events.append({
                'project_code': row[0],
                'station_id': row[1],
                'platform': row[2],
                'collection_method': row[3],
                'collection_date': row[4],
                'submitted_by': row[5]
            })
        
        return events
    
    def _get_otolith_images(self, species_id: int) -> List[Dict]:
        """Get otolith image information"""
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT otolith_id, image_url, detail_url
        FROM otolith_images WHERE species_id = ?
        """, (species_id,))
        
        images = []
        for row in cursor.fetchall():
            images.append({
                'otolith_id': row[0],
                'image_url': row[1],
                'detail_url': row[2]
            })
        
        return images
    
    def export_species_database(self, output_path: str):
        """Export integrated species database to JSON"""
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT scientific_name FROM species")
        
        database = {}
        for row in cursor.fetchall():
            scientific_name = row[0]
            database[scientific_name] = self.get_species_info(scientific_name)
        
        with open(output_path, 'w') as f:
            json.dump(database, f, indent=2)
        
        print(f"✓ Exported integrated database to {output_path}")
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


def main():
    """Build integrated database"""
    
    pipeline = DataIntegrationPipeline(
        taxonomy_path="/home/claude/datasets/Datasets/WORMS_taxonomy1.csv",
        edna_path="/home/claude/datasets/Datasets/edna_50mb.fa",
        otolith_metadata_path="/home/claude/datasets/Datasets/indobis_otolith_full_details.csv",
        life_history_path="/home/claude/datasets/Datasets/life_history_traits.xlsx",
        oceanographic_path="/home/claude/datasets/Datasets/Oceanography.csv",
        db_path="/home/claude/otolith_integrated.db"
    )
    
    # Build database
    pipeline.build_integrated_database()
    
    # Export to JSON
    pipeline.export_species_database("/home/claude/species_database.json")
    
    # Test retrieval
    print("\n" + "="*60)
    print("Testing Data Retrieval")
    print("="*60 + "\n")
    
    test_species = "Synagrops japonicus"
    info = pipeline.get_species_info(test_species)
    
    print(f"Species: {test_species}")
    print(json.dumps(info, indent=2)[:500] + "...")
    
    pipeline.close()


if __name__ == "__main__":
    main()
