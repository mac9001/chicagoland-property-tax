-- DuPage sales from IDOR MyDec PTAX-203 (data.illinois.gov dataset it54-y4c6, weekly).
-- Download: curl -G https://data.illinois.gov/resource/it54-y4c6.csv --data-urlencode "$where=line_1_county='DuPage'" --data-urlencode '$limit=500000' (plus a $select of the line_* columns used below)
create or replace table ptax as select *, replace(line_1_primary_pin,'-','') pin, date_recorded::date d from read_csv_auto('dup_all.csv');
create or replace table sale as select pin, d, line_11_full_consideration price, line_8_current_use use, line_1_lot_size_or_acreage lot, line_1_unit unit, declaration_id
from ptax where line_8_current_use='B' and coalesce(line_2_total_parcels,1)=1 and not coalesce(line_1_split_parcel,false)
 and not (coalesce(line_10b_sale_between_related,false) or coalesce(line_10c_transfer_of_100,false) or coalesce(line_10d_court_ordered_sale,false) or coalesce(line_10e_sale_in_lieu_of,false)
   or coalesce(line_10f_condemnation,false) or coalesce(line_10g_short_sale,false) or coalesce(line_10h_bank_reo,false) or coalesce(line_10i_auction_sale,false) or coalesce(line_10j_seller_buyer_is,false)
   or coalesce(line_10k_seller_buyer_is,false) or coalesce(line_10l_buyer_is_a_real,false) or coalesce(line_10n_buyer_is_an_adjacent,false) or coalesce(line_10p_trade_of_property,false) or coalesce(line_10q_sale_leaseback,false))
 and line_5_instrument_type in ('Warranty Deed','Trustee Deed','Special Warranty Deed','Deed in Trust','Executor Deed','Administrator''s Deed','Limited Warranty Deed')
 and line_11_full_consideration between 30000 and 15000000 and year(date_recorded::date)>=2014
 and not coalesce(line_9_new_construction,false) and not coalesce(line_9_demolition_damage,false)
qualify row_number() over (partition by pin, d order by declaration_id desc)=1;
