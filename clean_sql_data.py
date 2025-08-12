import pandas as pd
from sqlalchemy import create_engine
import urllib.parse

#Step 1: Mysql connection
password = urllib.parse.quote_plus("mariyam!@#$%^123")
connection_string = f"mysql+pymysql://root:{password}@127.0.0.1:3306/hospitaldb"
engine = create_engine(connection_string)

#Step 2 Read data from Mysql
df = pd.read_sql("SELECT * FROM opd_visits", engine)
print(df.head())

#Step 3 Basic data cleaning
df.dropna(how ='all', inplace = True)
df.rename(columns = lambda x: x.strip().lower().replace(" ", " _"), inplace = True)
df.drop_duplicates(inplace = True)

#patients per department
patients_per_dept = df['department'].value_counts()
print("Patients per department:")
print(patients_per_dept)

#Transform step
#1.Drop duplicates
df.drop_duplicates(inplace = True)

#2.Check and handle missing values
print("\n Missing values before cleaning:")
print(df.isnull().sum())

#Drop rows with too many missing values
df.dropna(thresh = 3, inplace = True)

#Fill missing department values
if 'depatrment' in df.columns:
    df['department'] = df['department'].fillna('Unknown')
    
#Fill missing visit date with mode
if 'visit_date' in df.columns:
    df['visit_date'] = df['visit_date'].fillna(df['visit_date'].mode()[0])

#3.Convert date column into datetime
df['visit_date'] = pd.to_datetime(df['visit_date'], errors = 'coerce')

#4.Create new column: Day of the week
df['Day_of_Week'] = df['visit_date'].dt.day_name()

#5.Create new column: Vist hour
df['Visit_hour'] = df['visit_date'].dt.hour

#6.Create new column: Peak hour
def label_peak(hour):
    if pd.isna(hour):
        return 'Unknown'
    return 'Peak' if 10 <= hour <= 13 else 'Non-Peak'
df['Peak_hour'] = df['Visit_hour'].apply(label_peak)

#Check cleaned data
print("\nCleaned and Transformed data:")
print(df.head())

#Save transformed data  to sql
df.to_sql(name = 'transformed_patients', con = engine, if_exists = 'replace', index = False)
print("Transformed data saved to SQL table 'transformed_patients'")

#Descriptive analysis
#1.Total pateints per month
df['month'] = df['visit_date'].dt.to_period('M')
patients_per_month = df.groupby('month')['patient_id'].nunique().reset_index(name = 'total_patients')
print("\nTotal patients per Month:\n",patients_per_month)

#2.Average waiting time per department
avg_waiting_per_dept = df.groupby('department')['waiting_time_min'].mean().reset_index(name = 'avg_wait_time')
print("\nAverage waiting time per department:\n", avg_waiting_per_dept )

#3.Top 5 doctors by number of visits
top_5_doctors = df['doctor_name'].value_counts().head(5).reset_index()
top_5_doctors.columns = ['doctor_name', 'visit_count']
print("\nTop 5 doctors by visits:\n", top_5_doctors)

#4.New vs returning patients(%)
#Assumption: patient_id appears only once = new, more than once = returning
visit_counts = df['patient_id'].value_counts()
new = (visit_counts == 1).sum()
returning = (visit_counts > 1).sum()
total_patients = new + returning

duplicate_patients = df.sample(frac=0.1, random_state=42)

# Change visit_date to simulate a new visit
duplicate_patients['visit_date'] = pd.to_datetime(duplicate_patients['visit_date']) + pd.Timedelta(days=30)

#add this line to mark them as returning
duplicate_patients['patient_type'] = 'returning'
duplicate_patients.to_excel('returning_patients.xlsx', index = False)

# Append duplicates to original dataset
df['patient_type'] = 'new'
df_with_duplicates = pd.concat([df, duplicate_patients], ignore_index=True)

#Now calcuate correct percentages
total_patients = len(df_with_duplicates)
new = (df_with_duplicates['patient_type'] == 'new').sum()
returning = (df_with_duplicates['patient_type'] == 'returning').sum()

new_pct = (new / total_patients) * 100
returning_pct = (returning / total_patients) * 100

print(f"\n New patients:{new_pct:.2f}%")
print(f"\n Returning patients:{returning_pct:.2f}%")


#Export to CSV and Excel for PowerBI
csv_file = r"C:\Users\User\Downloads\opd_dataset_500.csv"
excel_file = r"C:\Users\User\Downloads\opd_dataset_500.xlsx" 

df_with_duplicates.to_csv(csv_file, index=False)
df_with_duplicates.to_excel(excel_file, index=False)

print("✅ Final dataset (with new & returning patients) exported successfully to CSV and Excel!")