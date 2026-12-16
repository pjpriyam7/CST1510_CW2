"""
two_factor.py - Two-factor authentication (2FA) with Google Authenticator.
"""
import io
import pyotp
import qrcode

class TwoFactor:
    """Manage secret keys,QR codes and 6-digit code verification for 2FA"""

    ISSUER = "RepoInsight"       # the app name will appear in the user's autheticator app

    def new_secret(self):
        """Genearte a new random secret key for a user"""
        return pyotp.random_base32()

    def uri(self, secret, username):
        """Create the special link that gets turned into a QR code for the authenticator app"""
        return pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=self.ISSUER)

    def qr_png(self, uri):
        """convert the setup link into a QR code image and return it as raw PNG data"""
        buffer = io.BytesIO()
        qrcode.make(uri).save(buffer, format="PNG")
        return buffer.getvalue()

    def verify(self, secret, code):
        """Check if the 6-digit code entered by the user matches their secret key"""
        code = (code or "").strip().replace(" ", "")  

        #Quickly reject if the secret is missing or the code is not 6 numbers
        if not secret or not (code.isdigit() and len(code) == 6):
            return False
        #Allow a 30s buffer( 1 step before or after) in case the phone and server clocks are slightly out of sync
        return pyotp.TOTP(secret).verify(code, valid_window=1)

#Create one shared instance to use across both the login and profile pages
two_factor = TwoFactor()