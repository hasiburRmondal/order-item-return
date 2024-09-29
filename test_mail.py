import smtplib

try:
    server = smtplib.SMTP('smtp.gmail.com', 587)  # Connect to Gmail's SMTP server
    server.starttls()  # Start TLS encryption
    server.login('hasibur959@gmail.com', 'antl wiaf rmfq tybn')  # Login
    print("Connected successfully!")
except Exception as e:
    print(f"Failed to connect: {e}")
