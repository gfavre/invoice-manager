
import pandas as pd
from django_countries.fields import Country

from beyondtheadmin.clients.models import Client
from beyondtheadmin.companies.models import Company


xls_file_path = "/home/greg/temp/FIT.xlsx"
df = pd.read_excel(xls_file_path)
company = Company.objects.order_by("-created")[0]

for index, row in df.iterrows():
    # Extract data from the DataFrame
    first_name = row["prénom"]
    last_name = row["nom"]
    address = row["adresse"]
    zip_code = row["Code postal"]
    city = row["Localité"]
    country_code = "FR" if row["Pays"] == "France" else "CH"
    email = row["E-mail"]
    slug = create_slug(last_name)

    # Create or update Client object based on the email (or any other unique identifier)
    client, created = Client.objects.update_or_create(
        contact_email=email,
        company=company,
        defaults={
            "contact_first_name": first_name,
            "contact_last_name": last_name,
            "address": address,
            "zip_code": zip_code,
            "city": city,
            "country": Country(country_code),  # Assuming you have a valid ISO country code
            "client_type": Client.TYPES.person,  # Assuming these are persons and not companies
            "slug": slug,
            "vat_rate": 0,
        },
    )
    if created:
        print(f"Created client: {first_name} {last_name}")
    else:
        print(f"Updated client: {first_name} {last_name}")
