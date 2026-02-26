"""
CORRECTED Django Data Import Script
Location: scripts/populate_db.py

This version correctly maps Excel columns based on the Data_Dictionary sheet
Column order matches footwear_materials_complete.xlsx structure
"""

import os
import sys
import django
from decimal import Decimal
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

# Import models after Django setup
from apps.materials.models import Material, CategorySummary
from apps.core.models import ComponentRequirement

# For Excel reading
import openpyxl


def safe_decimal(value, default=None):
    """Safely convert value to Decimal"""
    if value is None or value == '':
        return default
    try:
        return Decimal(str(value))
    except:
        return default


def safe_int(value, default=None):
    """Safely convert value to integer"""
    if value is None or value == '':
        return default
    try:
        return int(float(value))
    except:
        return default


def safe_string(value, default=''):
    """Safely convert value to string"""
    if value is None:
        return default
    return str(value).strip()


def get_updated_properties():
    """
    Returns updated properties for materials that were missing data
    Based on research - CORRECTED field mapping
    """
    
    return {
        'Recycled Materials': {
            'description': 'Sustainable materials made from recycled polyester (RPET), post-consumer footwear waste, and upcycled textile fibers.',
            'alternate_names': 'RPET, Recycled Polyester, Upcycled Materials',
            'thickness_range': '0.8–2.5',
            'thickness_min': Decimal('0.8'),
            'thickness_max': Decimal('2.5'),
            'thickness_avg': Decimal('1.65'),
            'tensile_strength_min': Decimal('3.5'),
            'tensile_strength_max': Decimal('7.0'),
            'tensile_strength_avg': Decimal('5.25'),
            'force_min': 350,
            'force_max': 700,
            'force_avg': 525,
            'elongation_min': 30,
            'elongation_max': 80,
            'elongation_avg': 55,
            'flex_cycles_min': 50000,
            'flex_cycles_max': 150000,
            'flex_cycles_avg': 100000,
            'tear_strength_min': 15,
            'tear_strength_max': 35,
            'tear_strength_avg': 25,
            'hand_feel_rating': 7,
            'durability_rating': Decimal('7.8'),
            'finish_quality_rating': Decimal('7.5'),
            'overall_rating': Decimal('7.7'),
            'density_min': Decimal('0.95'),
            'density_max': Decimal('1.25'),
            'density_avg': Decimal('1.1'),
            'cost_min': Decimal('8.5'),
            'cost_max': Decimal('15.0'),
            'cost_avg': Decimal('11.75'),
            'surface_description': 'Varied texture depending on source material',
            'breathability': 'Medium',
            'water_resistance': 'Medium',
            'flexibility': 'Medium',
            'sustainability_rating': 'Very High',
            'eco_friendly': 'Yes',
            'special_notes': 'Properties vary based on source material composition. Suitable for insoles, linings.',
            'reference_source': 'MDPI Sustainability Research',
            'reference_url': 'https://www.mdpi.com/2071-1050/16/21/9195'
        },
        'Plant-Based Leather': {
            'description': 'Innovative leather alternative from pineapple fibers (Pinatex), mushroom mycelium, or cactus.',
            'alternate_names': 'Pinatex, Mushroom Leather, Mycelium Leather, Cactus Leather',
            'thickness_range': '0.8–2.0',
            'thickness_min': Decimal('0.8'),
            'thickness_max': Decimal('2.0'),
            'thickness_avg': Decimal('1.4'),
            'tensile_strength_min': Decimal('4.0'),
            'tensile_strength_max': Decimal('6.5'),
            'tensile_strength_avg': Decimal('5.25'),
            'force_min': 400,
            'force_max': 650,
            'force_avg': 525,
            'elongation_min': 25,
            'elongation_max': 100,
            'elongation_avg': 62,
            'flex_cycles_min': 80000,
            'flex_cycles_max': 210000,
            'flex_cycles_avg': 145000,
            'tear_strength_min': 18,
            'tear_strength_max': 38,
            'tear_strength_avg': 28,
            'hand_feel_rating': 8,
            'durability_rating': Decimal('7.3'),
            'finish_quality_rating': Decimal('7.5'),
            'overall_rating': Decimal('7.4'),
            'density_min': Decimal('0.75'),
            'density_max': Decimal('1.1'),
            'density_avg': Decimal('0.92'),
            'cost_min': Decimal('15.0'),
            'cost_max': Decimal('35.0'),
            'cost_avg': Decimal('25.0'),
            'surface_description': 'Natural texture varying by source plant',
            'breathability': 'High',
            'water_resistance': 'Medium',
            'flexibility': 'Medium',
            'sustainability_rating': 'Very High',
            'eco_friendly': 'Yes',
            'special_notes': 'Performance depends on base material. Often requires coating for enhanced durability.',
            'reference_source': 'MDPI Sustainability Research',
            'reference_url': 'https://www.mdpi.com/2071-1050/15/21/15400'
        },
        'Organic Cotton': {
            'description': 'Natural cotton fiber grown without synthetic pesticides. Breathable and biodegradable.',
            'alternate_names': 'Eco-Cotton, Natural Cotton, Sustainable Cotton',
            'thickness_range': '0.3–1.5',
            'thickness_min': Decimal('0.3'),
            'thickness_max': Decimal('1.5'),
            'thickness_avg': Decimal('0.9'),
            'tensile_strength_min': Decimal('3.0'),
            'tensile_strength_max': Decimal('5.5'),
            'tensile_strength_avg': Decimal('4.25'),
            'force_min': 300,
            'force_max': 550,
            'force_avg': 425,
            'elongation_min': 7,
            'elongation_max': 11,
            'elongation_avg': 9,
            'flex_cycles_min': 30000,
            'flex_cycles_max': 80000,
            'flex_cycles_avg': 55000,
            'tear_strength_min': 12,
            'tear_strength_max': 28,
            'tear_strength_avg': 20,
            'hand_feel_rating': 9,
            'durability_rating': Decimal('6.5'),
            'finish_quality_rating': Decimal('6.0'),
            'overall_rating': Decimal('6.3'),
            'density_min': Decimal('0.45'),
            'density_max': Decimal('0.75'),
            'density_avg': Decimal('0.6'),
            'cost_min': Decimal('5.0'),
            'cost_max': Decimal('12.0'),
            'cost_avg': Decimal('8.5'),
            'surface_description': 'Soft woven or knitted texture',
            'breathability': 'Very High',
            'water_resistance': 'Low',
            'flexibility': 'Very Soft',
            'sustainability_rating': 'Very High',
            'eco_friendly': 'Yes',
            'special_notes': 'Excellent breathability. Weakens when wet. Suitable for linings and casual uppers.',
            'reference_source': 'Cotton Research Studies',
            'reference_url': 'https://jcottonres.biomedcentral.com/articles/10.1186/s42397-023-00139-w'
        }
    }


def import_materials_database(file_path):
    """
    Import data from Materials_Database sheet - CORRECTED column mapping
    """
    print("Starting Materials Database import...")
    
    wb = openpyxl.load_workbook(file_path)
    ws = wb['Materials_Database']
    
    # Get all rows (NO header row in this sheet - starts with data)
    rows = list(ws.values)
    
    # Get updated properties
    updated_props = get_updated_properties()
    
    materials_created = 0
    materials_updated = 0
    
    for row_data in rows:  # No header to skip
        try:
            material_id = safe_string(row_data[0])
            material_name = safe_string(row_data[2])
            
            if not material_id or not material_name:
                continue
            
            # Check if this needs updates
            if material_name in updated_props:
                print(f"\nUpdating {material_name} with researched properties...")
                props = updated_props[material_name]
                
                material_data = {
                    'material_code': safe_string(row_data[1]),
                    'material_name': material_name,
                    'category': safe_string(row_data[3]),
                    'grade': safe_string(row_data[4]) if row_data[4] else None,
                    'description': props['description'],
                    'alternate_names': props['alternate_names'],
                    'thickness_range': props['thickness_range'],
                    'thickness_min': props['thickness_min'],
                    'thickness_max': props['thickness_max'],
                    'thickness_avg': props['thickness_avg'],
                    'tensile_strength_min': props['tensile_strength_min'],
                    'tensile_strength_max': props['tensile_strength_max'],
                    'tensile_strength_avg': props['tensile_strength_avg'],
                    'force_min': props['force_min'],
                    'force_max': props['force_max'],
                    'force_avg': props['force_avg'],
                    'elongation_min': props['elongation_min'],
                    'elongation_max': props['elongation_max'],
                    'elongation_avg': props['elongation_avg'],
                    'flex_cycles_min': props['flex_cycles_min'],
                    'flex_cycles_max': props['flex_cycles_max'],
                    'flex_cycles_avg': props['flex_cycles_avg'],
                    'tear_strength_min': props['tear_strength_min'],
                    'tear_strength_max': props['tear_strength_max'],
                    'tear_strength_avg': props['tear_strength_avg'],
                    'hand_feel_rating': props['hand_feel_rating'],
                    'durability_rating': props['durability_rating'],
                    'finish_quality_rating': props['finish_quality_rating'],
                    'overall_rating': props['overall_rating'],
                    'density_min': props['density_min'],
                    'density_max': props['density_max'],
                    'density_avg': props['density_avg'],
                    'cost_min': props['cost_min'],
                    'cost_max': props['cost_max'],
                    'cost_avg': props['cost_avg'],
                    'surface_description': props['surface_description'],
                    'breathability': props['breathability'],
                    'water_resistance': props['water_resistance'],
                    'flexibility': props['flexibility'],
                    'sustainability_rating': props['sustainability_rating'],
                    'eco_friendly': props['eco_friendly'],
                    'special_notes': props['special_notes'],
                    'reference_source': props['reference_source'],
                    'reference_url': props['reference_url'],
                }
            else:
                # Use data from Excel - CORRECT column mapping
                material_data = {
                    'material_code': safe_string(row_data[1]),
                    'material_name': material_name,
                    'category': safe_string(row_data[3]),
                    'grade': safe_string(row_data[4]) if row_data[4] else None,
                    'description': safe_string(row_data[5]) if row_data[5] else None,
                    'alternate_names': safe_string(row_data[6]) if row_data[6] else None,
                    # Thickness (7-10)
                    'thickness_range': safe_string(row_data[7]) if row_data[7] else None,
                    'thickness_min': safe_decimal(row_data[8]),
                    'thickness_max': safe_decimal(row_data[9]),
                    'thickness_avg': safe_decimal(row_data[10]),
                    # Tensile Strength (11-13)
                    'tensile_strength_min': safe_decimal(row_data[11]),
                    'tensile_strength_max': safe_decimal(row_data[12]),
                    'tensile_strength_avg': safe_decimal(row_data[13]),
                    # Force (14-16)
                    'force_min': safe_int(row_data[14]),
                    'force_max': safe_int(row_data[15]),
                    'force_avg': safe_int(row_data[16]),
                    # Elongation (17-19)
                    'elongation_min': safe_int(row_data[17]),
                    'elongation_max': safe_int(row_data[18]),
                    'elongation_avg': safe_int(row_data[19]),
                    # Flex Cycles (20-22)
                    'flex_cycles_min': safe_int(row_data[20]),
                    'flex_cycles_max': safe_int(row_data[21]),
                    'flex_cycles_avg': safe_int(row_data[22]),
                    # Tear Strength (23-25)
                    'tear_strength_min': safe_int(row_data[23]),
                    'tear_strength_max': safe_int(row_data[24]),
                    'tear_strength_avg': safe_int(row_data[25]),
                    # Ratings (26-29)
                    'hand_feel_rating': safe_int(row_data[26]),
                    'durability_rating': safe_decimal(row_data[27]),
                    'finish_quality_rating': safe_decimal(row_data[28]),
                    'overall_rating': safe_decimal(row_data[29]),
                    # Density (30-32)
                    'density_min': safe_decimal(row_data[30]),
                    'density_max': safe_decimal(row_data[31]),
                    'density_avg': safe_decimal(row_data[32]),
                    # Cost (33-35)
                    'cost_min': safe_decimal(row_data[33]),
                    'cost_max': safe_decimal(row_data[34]),
                    'cost_avg': safe_decimal(row_data[35]),
                    # Categorical (36-41)
                    'surface_description': safe_string(row_data[36]) if row_data[36] else None,
                    'breathability': safe_string(row_data[37]) if row_data[37] else None,
                    'water_resistance': safe_string(row_data[38]) if row_data[38] else None,
                    'flexibility': safe_string(row_data[39]) if row_data[39] else None,
                    'sustainability_rating': safe_string(row_data[40]) if row_data[40] else None,
                    'eco_friendly': safe_string(row_data[41]) if row_data[41] else None,
                    # Additional (42-43)
                    'special_notes': safe_string(row_data[42]) if row_data[42] else None,
                    'reference_source': safe_string(row_data[43]) if row_data[43] else None,
                }
            
            # Create or update material
            material, created = Material.objects.update_or_create(
                material_id=material_id,
                defaults=material_data
            )
            
            if created:
                materials_created += 1
                print(f"✓ Created: {material_name}")
            else:
                materials_updated += 1
                print(f"✓ Updated: {material_name}")
            
        except Exception as e:
            print(f"✗ Error processing {material_name if 'material_name' in locals() else 'unknown'}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    wb.close()
    print(f"\nMaterials Database import complete!")
    print(f"Created: {materials_created}, Updated: {materials_updated}")


def import_component_requirements(file_path):
    """
    Import data from Component_Requirements sheet
    """
    print("\nStarting Component Requirements import...")
    
    wb = openpyxl.load_workbook(file_path)
    ws = wb['Component_Requirements']
    
    rows = list(ws.values)
    headers = rows[0]
    
    requirements_created = 0
    requirements_updated = 0
    
    for row_data in rows[1:]:
        try:
            component = safe_string(row_data[0])
            footwear_type = safe_string(row_data[1])
            
            if not component or not footwear_type:
                continue
            
            requirement_data = {
                'tensile_min': safe_decimal(row_data[2]),
                'elongation_min': safe_decimal(row_data[3]),
                'tear_min': safe_decimal(row_data[4]),
                'durability_min': safe_decimal(row_data[5]),
                'breathability': safe_string(row_data[6]) if row_data[6] else None,
                'water_resistance': safe_string(row_data[7]) if row_data[7] else None,
                'recommended_categories': safe_string(row_data[8]) if row_data[8] else None,
                'priority_properties': safe_string(row_data[9]) if row_data[9] else None,
            }
            
            requirement, created = ComponentRequirement.objects.update_or_create(
                component=component,
                footwear_type=footwear_type,
                defaults=requirement_data
            )
            
            if created:
                requirements_created += 1
                print(f"✓ Created: {component} - {footwear_type}")
            else:
                requirements_updated += 1
                print(f"✓ Updated: {component} - {footwear_type}")
            
        except Exception as e:
            print(f"✗ Error: {e}")
            continue
    
    wb.close()
    print(f"Component Requirements complete! Created: {requirements_created}, Updated: {requirements_updated}")


def import_category_summaries(file_path):
    """
    Import data from Category_Summary sheet
    """
    print("\nStarting Category Summaries import...")
    
    wb = openpyxl.load_workbook(file_path)
    ws = wb['Category_Summary']
    
    rows = list(ws.values)
    
    summaries_created = 0
    summaries_updated = 0
    
    for row_data in rows[2:]:
        try:
            if not row_data or not row_data[0]:
                continue
                
            category = safe_string(row_data[0])
            
            if category in ['MATERIAL CATEGORIES OVERVIEW', 'Category', '']:
                continue
            
            summary_data = {
                'material_count': 0,
                'description': safe_string(row_data[2]) if len(row_data) > 2 else None,
                'typical_applications': safe_string(row_data[3]) if len(row_data) > 3 else None,
            }
            
            summary, created = CategorySummary.objects.update_or_create(
                category=category,
                defaults=summary_data
            )
            
            if created:
                summaries_created += 1
                print(f"✓ Created category: {category}")
            else:
                summaries_updated += 1
                print(f"✓ Updated category: {category}")
                
            summary.update_material_count()
            
        except Exception as e:
            print(f"✗ Error: {e}")
            continue
    
    wb.close()
    print(f"Category Summaries complete! Created: {summaries_created}, Updated: {summaries_updated}")


def main():
    """Main import function"""
    file_path = BASE_DIR / 'footwear_materials_complete.xlsx'
    
    if not file_path.exists():
        file_path = Path('/mnt/user-data/uploads/footwear_materials_complete.xlsx')
    
    if not file_path.exists():
        print(f"❌ Error: File not found at {file_path}")
        return
    
    print("="*80)
    print("FDDI Footwear Materials Database Import - CORRECTED VERSION")
    print("="*80)
    print("\nUpdated materials with researched properties:")
    print("  - Recycled Materials")
    print("  - Plant-Based Leather")
    print("  - Organic Cotton")
    print("="*80)
    
    try:
        import_materials_database(file_path)
        import_component_requirements(file_path)
        import_category_summaries(file_path)
        
        print("\n" + "="*80)
        print("✓ Import process complete!")
        print("="*80)
        
        print("\nDatabase Statistics:")
        print(f"Total Materials: {Material.objects.count()}")
        print(f"Total Component Requirements: {ComponentRequirement.objects.count()}")
        print(f"Total Categories: {CategorySummary.objects.count()}")
        
        print("\nMaterials by Category:")
        for category in CategorySummary.objects.all():
            print(f"  {category.category}: {category.material_count} materials")
        
    except Exception as e:
        print(f"\n❌ Error during import: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()