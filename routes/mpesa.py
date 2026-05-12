# import base64
# import datetime

# import requests
# from flask import Blueprint, jsonify, request
# from requests.auth import HTTPBasicAuth


# mpesa_bp = Blueprint("mpesa", __name__, url_prefix="/api")


# @mpesa_bp.route("/mpesa_payment", methods=["POST"])
# def mpesa_payment():
#     amount = request.form["amount"]
#     phone = request.form["phone"]

#     consumer_key = "GTWADFxIpUfDoNikNGqq1C3023evM6UH"
#     consumer_secret = "amFbAoUByPV2rM5A"

#     api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
#     response = requests.get(api_url, auth=HTTPBasicAuth(consumer_key, consumer_secret))
#     data = response.json()
#     access_token = "Bearer" + " " + data["access_token"]

#     timestamp = datetime.datetime.today().strftime("%Y%m%d%H%M%S")
#     passkey = "bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919"
#     business_short_code = "174379"
#     data = business_short_code + passkey + timestamp
#     encoded = base64.b64encode(data.encode())
#     password = encoded.decode()

#     payload = {
#         "BusinessShortCode": "174379",
#         "Password": password,
#         "Timestamp": timestamp,
#         "TransactionType": "CustomerPayBillOnline",
#         "Amount": amount,
#         "PartyA": phone,
#         "PartyB": "174379",
#         "PhoneNumber": phone,
#         "CallBackURL": "https://coding.co.ke/api/confirm.php",
#         "AccountReference": " chui SokoGarden Online",
#         "TransactionDesc": "Payments for Products",
#     }

#     headers = {
#         "Authorization": access_token,
#         "Content-Type": "application/json",
#     }

#     url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
#     response = requests.post(url, json=payload, headers=headers)
#     print(response.text)

#     return jsonify({"message": "An MPESA Prompt has been sent to Your Phone, Please Check & Complete Payment"})
