BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
PRODUCT_TYPES = ['Whole', 'RBC', 'Plasma']
TEST_OUTCOMES = ['negative', 'positive']
CHRONIC_OPTIONS = [
    "سكري (Diabetes)",
    "ضغط عالي (Hypertension)",
    "أمراض قلبية (Heart disease)",
    "التهاب كبدي (Hepatitis)",
    "سرطان (Cancer)",
    "أخرى (Other)",
]

COMPATIBILITY = {
    'O-': ['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+'],
    'O+': ['O+', 'A+', 'B+', 'AB+'],
    'A-': ['A-', 'A+', 'AB-', 'AB+'],
    'A+': ['A+', 'AB+'],
    'B-': ['B-', 'B+', 'AB-', 'AB+'],
    'B+': ['B+', 'AB+'],
    'AB-': ['AB-', 'AB+'],
    'AB+': ['AB+'],
}
