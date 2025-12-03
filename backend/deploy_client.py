"""
CLI Tool for Deploying Clients
Interactive command-line interface for client deployment

File: deploy_client.py
"""
import json
import sys
from datetime import datetime
from src.deployment_service import DeploymentService

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.CYAN}{Colors.BOLD}{'='*70}{Colors.END}")
    print(f"{Colors.CYAN}{Colors.BOLD}{text.center(70)}{Colors.END}")
    print(f"{Colors.CYAN}{Colors.BOLD}{'='*70}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.END}")

def get_input(prompt, default=None, required=True):
    """Get user input with optional default"""
    if default:
        prompt_text = f"{prompt} [{default}]: "
    else:
        prompt_text = f"{prompt}: "

    value = input(prompt_text).strip()

    if not value and default:
        return default

    if not value and required:
        print_error("This field is required!")
        return get_input(prompt, default, required)

    return value

def get_number_input(prompt, default=None, min_val=None, max_val=None):
    """Get numeric input with validation"""
    while True:
        try:
            value = get_input(prompt, default, required=default is None)
            num = int(value) if value else default

            if min_val is not None and num < min_val:
                print_error(f"Value must be at least {min_val}")
                continue

            if max_val is not None and num > max_val:
                print_error(f"Value must be at most {max_val}")
                continue

            return num
        except ValueError:
            print_error("Please enter a valid number")

def get_yes_no(prompt, default='y'):
    """Get yes/no input"""
    value = input(f"{prompt} [{'Y/n' if default == 'y' else 'y/N'}]: ").strip().lower()

    if not value:
        return default == 'y'

    return value in ['y', 'yes']

def save_deployment_package(deployment, filename='deployment_package.json'):
    """Save deployment package to JSON file"""
    try:
        with open(filename, 'w') as f:
            json.dump(deployment.to_dict(), f, indent=2)
        print_success(f"Deployment package saved to: {filename}")
        return True
    except Exception as e:
        print_error(f"Failed to save deployment package: {e}")
        return False

def print_credentials(deployment):
    """Print client credentials in a formatted way"""
    print_header("CLIENT CREDENTIALS")

    print(f"{Colors.BOLD}Organization:{Colors.END}")
    print(f"  Name: {deployment.organization['name']}")
    print(f"  Email: {deployment.organization['contact_email']}")

    print(f"\n{Colors.BOLD}License:{Colors.END}")
    print(f"  License Key: {Colors.YELLOW}{deployment.license['license_key']}{Colors.END}")
    print(f"  Status: {deployment.license['status']}")
    print(f"  Issued: {deployment.license['issue_date'][:10]}")
    print(f"  Expires: {deployment.license['expiry_date']}")
    print(f"  Max Users: {deployment.license['max_users']}")
    print(f"  Max Statements: {'Unlimited' if deployment.license['max_statements'] == -1 else deployment.license['max_statements']}")

    print(f"\n{Colors.BOLD}Admin Login Credentials:{Colors.END}")
    print(f"  Username: {Colors.GREEN}{deployment.credentials['username']}{Colors.END}")
    print(f"  Password: {Colors.GREEN}{deployment.credentials['password']}{Colors.END}")
    print(f"  Email: {deployment.admin_user['email']}")

    print(f"\n{Colors.YELLOW}⚠️  IMPORTANT: Save these credentials securely!{Colors.END}")
    print(f"{Colors.YELLOW}   The password cannot be retrieved later.{Colors.END}\n")

def deploy_client_interactive():
    """Interactive client deployment"""
    print_header("CLIENT DEPLOYMENT WIZARD")

    print_info("This wizard will guide you through deploying a new client.")
    print_info("Press Ctrl+C at any time to cancel.\n")

    try:
        # Organization Information
        print(f"\n{Colors.BOLD}1. Organization Information{Colors.END}")
        print("-" * 70)

        org_name = get_input("Organization Name (e.g., 'XYZ Bank Nigeria')")
        contact_email = get_input("Contact Email")
        contact_phone = get_input("Contact Phone", required=False)
        contact_person = get_input("Contact Person Name", required=False)
        address = get_input("Address", required=False)

        # License Configuration
        print(f"\n{Colors.BOLD}2. License Configuration{Colors.END}")
        print("-" * 70)

        duration_months = get_number_input("License Duration (months)", default=12, min_val=1)
        max_users = get_number_input("Maximum Users", default=5, min_val=1)

        print_info("Set max statements to -1 for unlimited")
        max_statements = get_number_input("Maximum Statements", default=-1, min_val=-1)

        # Features
        print(f"\n{Colors.BOLD}3. Features{Colors.END}")
        print("-" * 70)

        features = {
            'basic_analysis': True,
            'advanced_analytics': get_yes_no("Enable Advanced Analytics?", 'y'),
            'chatbot': get_yes_no("Enable Chatbot?", 'y'),
            'export': get_yes_no("Enable Export?", 'y'),
            'api_access': get_yes_no("Enable API Access?", 'n')
        }

        # Admin User
        print(f"\n{Colors.BOLD}4. Admin User{Colors.END}")
        print("-" * 70)

        admin_email = get_input("Admin Email")
        admin_username = get_input("Admin Username")
        admin_first_name = get_input("Admin First Name", required=False)
        admin_last_name = get_input("Admin Last Name", required=False)

        # Notes
        print(f"\n{Colors.BOLD}5. Additional Notes{Colors.END}")
        print("-" * 70)
        notes = get_input("Notes (optional)", required=False)

        # Confirmation
        print_header("DEPLOYMENT SUMMARY")

        print(f"Organization: {Colors.BOLD}{org_name}{Colors.END}")
        print(f"Contact: {contact_email}")
        print(f"License: {duration_months} months, {max_users} users, ", end='')
        print(f"{'Unlimited' if max_statements == -1 else max_statements} statements")
        print(f"Admin: {admin_username} ({admin_email})")
        print(f"Features: {', '.join([k for k, v in features.items() if v])}")

        print()
        if not get_yes_no("Proceed with deployment?", 'y'):
            print_warning("Deployment cancelled")
            return

        # Deploy
        print(f"\n{Colors.YELLOW}Deploying client...{Colors.END}")

        deployment_service = DeploymentService()

        deployment, error = deployment_service.deploy_complete_client(
            org_name=org_name,
            contact_email=contact_email,
            admin_email=admin_email,
            admin_username=admin_username,
            license_duration_months=duration_months,
            max_users=max_users,
            max_statements=max_statements,
            contact_phone=contact_phone,
            contact_person=contact_person,
            address=address,
            admin_first_name=admin_first_name,
            admin_last_name=admin_last_name,
            features=features,
            notes=notes,
            issued_by='CLI Deployment Tool'
        )

        if error:
            print_error(f"Deployment failed: {error}")
            return

        print_success("Client deployed successfully!")

        # Show credentials
        print_credentials(deployment)

        # Save package
        if get_yes_no("Save deployment package to file?", 'y'):
            filename = f"deployment_{org_name.replace(' ', '_').lower()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            save_deployment_package(deployment, filename)

        print_header("DEPLOYMENT COMPLETE")
        print_info("Next steps:")
        print("  1. Send credentials to client securely")
        print("  2. Client installs application")
        print("  3. Client logs in with provided credentials")
        print("  4. Client creates analyst accounts as needed\n")

    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Deployment cancelled by user{Colors.END}\n")
        sys.exit(0)
    except Exception as e:
        print_error(f"Deployment error: {e}")
        sys.exit(1)

def list_clients():
    """List all deployed clients"""
    print_header("DEPLOYED CLIENTS")

    try:
        deployment_service = DeploymentService()
        clients = deployment_service.get_all_clients()

        if not clients:
            print_info("No clients deployed yet")
            return

        for i, client in enumerate(clients, 1):
            status = f"{Colors.GREEN}Active{Colors.END}" if client['is_active'] else f"{Colors.RED}Inactive{Colors.END}"
            license_status = client['license_status'] or 'No license'

            print(f"\n{Colors.BOLD}{i}. {client['name']}{Colors.END}")
            print(f"   Status: {status}")
            print(f"   License: {client['license_key'] or 'N/A'} ({license_status})")
            print(f"   Users: {client['current_users']}/{client['max_users'] or 'N/A'}")
            print(f"   Contact: {client['contact_email']}")
            print(f"   Deployed: {client['created_at'][:10]}")

        print()

    except Exception as e:
        print_error(f"Failed to list clients: {e}")

def main_menu():
    """Main menu"""
    while True:
        print_header("CLIENT DEPLOYMENT MANAGER")

        print("1. Deploy New Client")
        print("2. List All Clients")
        print("3. Exit")

        choice = input("\nSelect option (1-3): ").strip()

        if choice == '1':
            deploy_client_interactive()
        elif choice == '2':
            list_clients()
        elif choice == '3':
            print(f"\n{Colors.CYAN}Goodbye!{Colors.END}\n")
            break
        else:
            print_error("Invalid option. Please select 1-3")

        input("\nPress Enter to continue...")

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.CYAN}Goodbye!{Colors.END}\n")
        sys.exit(0)
