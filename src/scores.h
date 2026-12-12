#ifndef SCORES_H
#define SCORES_H
#include <stdint.h>
void label(uint8_t x,uint8_t y,const char *s);
void scores_load(void) BANKED;
void scores_show(void) BANKED;
extern volatile uint8_t on_name_entry,name_cursor;
enum { CARD_NORMAL, CARD_NAME, CARD_HIGH };
uint8_t scores_update(uint8_t pilot,uint16_t rings) BANKED;
void stage_text(uint8_t number,const char *name,uint8_t record) BANKED;
#endif
