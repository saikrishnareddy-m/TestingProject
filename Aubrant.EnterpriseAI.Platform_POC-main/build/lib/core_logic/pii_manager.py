

import yaml
from pathlib import Path
from typing import Dict, List, Any, Union
import logging

logger = logging.getLogger(__name__)

class PIIManager:
    """
    Manages PII (Personally Identifiable Information) masking for all MCP services
    by reading from a central configuration file.
    """

    _config = None
    _config_path = Path(__file__).parents[2] / 'config' / 'pii.yaml'

    @classmethod
    def _load_central_config(cls) -> Dict:
        """Load the central PII configuration from the YAML file."""
        if cls._config is not None:
            return cls._config

        try:
            if not cls._config_path.exists():
                logger.error(f"Central PII config file not found: {cls._config_path}")
                cls._config = {}
                return cls._config

            with open(cls._config_path, 'r') as file:
                cls._config = yaml.safe_load(file)
                logger.info(f"Loaded central PII config from {cls._config_path}")
                return cls._config if cls._config else {}
        except yaml.YAMLError as e:
            logger.error(f"Error parsing central PII YAML: {e}")
            cls._config = {}
            return cls._config

    def __init__(self, service: str):
        """
        Initialize PII Manager for a specific service.
        
        Args:
            service: Service name (e.g., 'harvest' or 'quickbooks')
        """
        self.service = service.lower()
        self.central_config = self._load_central_config()
        self.service_pii_config = self.central_config.get(self.service, {})
        
        if not self.service_pii_config:
            logger.warning(f"No PII configuration found for service '{self.service}' in central config.")

    def mask_response(self, response: Union[Dict, List]) -> Union[Dict, List]:
        """Recursively mask PII fields in a response dictionary or list."""
        if isinstance(response, dict):
            masked = {}
            for k, v in response.items():
                masked[k] = self.mask_field(k, v)
            return masked
        elif isinstance(response, list):
            return [self.mask_response(item) for item in response]
        return response

    def mask_field(self, field_name: str, value: Any) -> Any:
        """Mask a single field based on its PII level, handling nested structures."""
        if isinstance(value, dict):
            return self.mask_response(value)
        if isinstance(value, list):
            return self.mask_response(value)

        if value is None:
            return None
            
        level = self._find_pii_level(field_name)
        if level:
            return self._get_mask_by_level(level, str(value))
            
        return value

    def _find_pii_level(self, field_name: str) -> Optional[str]:
        """Find the PII level for a given field in the service's config."""
        config = self.service_pii_config.get('pii_levels', {})
        for level, level_config in config.items():
            fields = level_config.get('fields', [])
            if field_name in fields:
                return level
        return None

    def _get_mask_by_level(self, level: str, value: str) -> str:
        """Return appropriate mask based on PII level."""
        if level == 'high':
            return '********'
        elif level == 'medium':
            # Keep first 4 characters if the string is long enough
            return value[:4] + '****' if len(value) > 4 else '****'
        else:  # low or any other level
            return '[REDACTED]'

    def get_sensitive_fields(self, level: str) -> List[str]:
        """Get all sensitive fields for a specific PII level for the service."""
        config = self.service_pii_config.get('pii_levels', {})
        return config.get(level, {}).get('fields', [])


if __name__ == '__main__':
    # Test the refactored PII manager
    logging.basicConfig(level=logging.INFO)
    
    print("=== Testing Centralized PII Manager ===")

    # Sample response from a hypothetical service call
    harvest_response = {
        "users": [
            {
                "id": 1,
                "name": "John Doe",
                "email": "john.doe@example.com",
                "hourly_rate": 100.00
            },
            {
                "id": 2,
                "name": "Jane Smith",
                "email": "jane.smith@example.com",
                "hourly_rate": 120.50
            }
        ],
        "company_token": "abc-123-xyz-789"
    }

    qbo_response = {
        "customer_name": "Example Corp",
        "PrimaryEmailAddr": {"Address": "contact@example.com"},
        "tax_id": "12-3456789"
    }

    # Test Harvest PII masking
    harvest_pii = PIIManager('harvest')
    masked_harvest = harvest_pii.mask_response(harvest_response)
    print("\n--- Masked Harvest Response ---")
    print(json.dumps(masked_harvest, indent=2))

    # Test QuickBooks PII masking
    qbo_pii = PIIManager('quickbooks')
    masked_qbo = qbo_pii.mask_response(qbo_response)
    print("\n--- Masked QuickBooks Response ---")
    print(json.dumps(masked_qbo, indent=2))

