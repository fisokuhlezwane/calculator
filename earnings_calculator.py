from business_rules import BusinessRules
from datetime import datetime

class EarningsCalculator:
    def __init__(self):
        self.business_rules = BusinessRules()
    
    def calculate_sales_target(self, target_profit, expenses, selling_price, dealer_cost):
        """Calculate sales target for profit goal"""
        try:
            required_units = self.business_rules.calculate_sales_target(
                target_profit, expenses, selling_price, dealer_cost
            )
            
            return {
                'success': True,
                'required_units': required_units,
                'daily_target': required_units / 30,
                'weekly_target': required_units / 4
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def project_distributor_income(self, personal_sales, team_sales, commission_rate=0.1):
        """Project distributor income"""
        try:
            total_income = self.business_rules.calculate_distributor_income(
                personal_sales, team_sales, commission_rate
            )
            
            return {
                'success': True,
                'personal_profit': personal_sales,
                'team_commission': team_sales * commission_rate,
                'total_income': total_income
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}