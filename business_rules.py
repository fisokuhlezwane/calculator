class BusinessRules:
    """Business rules for financial calculations"""
    
    @staticmethod
    def calculate_sales_target(target_profit, expenses, selling_price, dealer_cost):
        """Calculate sales targets for profit goals"""
        profit_per_unit = selling_price - dealer_cost
        if profit_per_unit <= 0:
            return 0
        required_units = (target_profit + expenses) / profit_per_unit
        return max(0, required_units)
    
    @staticmethod
    def calculate_break_even(expenses, selling_price, dealer_cost):
        """Calculate break-even point"""
        profit_per_unit = selling_price - dealer_cost
        if profit_per_unit <= 0:
            return 0
        break_even_units = expenses / profit_per_unit
        return max(0, break_even_units)
    
    @staticmethod
    def calculate_distributor_income(personal_sales, team_sales, commission_rate):
        """Calculate distributor income with team commissions"""
        personal_profit = personal_sales
        team_commission = team_sales * commission_rate
        return personal_profit + team_commission