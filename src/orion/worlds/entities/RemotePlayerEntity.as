package orion.worlds.entities
{
   import orion.inventories.CharacterInventory;
   import orion.Experience;
   import orion.worlds.Item;
   import orion.worlds.ItemStack;
   import orion.worlds.Modification;
   import flash.utils.getQualifiedClassName;

   public final class RemotePlayerEntity extends ControlCharacterEntity
   {

      private var _inputFlags:int;

      private var _targetX:Number;

      private var _targetY:Number;

      private var _targetVX:Number;

      private var _targetVY:Number;

      private var _hasTarget:Boolean;

      public var networkPlayerId:int;

      public var respawnTimer:int;

      public function RemotePlayerEntity(param1:int, param2:Boolean)
      {
         super();
         this.networkPlayerId = param1;
         networkId = param1;
         networkReplica = param2;
         useNetworkAim = true;
         this.setInventory(new CharacterInventory());
         name = "Player " + param1;
      }

      public static function validInteger(value:*, minimum:Number, maximum:Number) : Boolean
      {
         return (value is Number || value is int || value is uint) && isFinite(Number(value)) && Number(value) == Math.floor(Number(value)) && Number(value) >= minimum && Number(value) <= maximum;
      }

      public static function validStackData(id:*, data:*, count:*) : Boolean
      {
         if(Item.ITEMS == null || !validInteger(id,1,Item.ITEMS.length - 1) || Item.ITEMS[int(id)] == null || !validInteger(data,int.MIN_VALUE,int.MAX_VALUE)) return false;
         var item:Item = Item.ITEMS[int(id)];
         if(!validInteger(count,1,item.maxStackSize)) return false;
         if(item.destroyable)
         {
            var modification:int = int(data) >>> 16;
            if((int(data) & 65535) > item.durability || modification >= Modification.MODIFICATIONS.length || modification != 0 && Modification.MODIFICATIONS[modification] == null) return false;
         }
         return true;
      }

      public static function safeInventory(data:Object) : Object
      {
         if(data == null || getQualifiedClassName(data) != "Object") throw new Error("INVALID_INVENTORY");
         var names:Array = ["items","armors","social_armors","projectiles"];
         var sizes:Array = [45,3,3,3];
         var result:Object = {};
         for(var n:int = 0; n < names.length; n++)
         {
            var values:Array = data[names[n]] as Array;
            if(values == null || values.length != sizes[n]) throw new Error("INVALID_INVENTORY_SIZE");
            var clean:Array = [];
            for(var i:int = 0; i < values.length; i++)
            {
               if(values[i] == null) clean.push(null);
               else
               {
                  var stack:Array = values[i] as Array;
                  if(stack == null || stack.length != 3 || !validStackData(stack[0],stack[1],stack[2])) throw new Error("INVALID_STACK");
                  clean.push([int(stack[0]),int(stack[1]),int(stack[2])]);
               }
            }
            result[names[n]] = clean;
         }
         return result;
      }

      public static function safeProfile(data:Object, imported:Boolean = true) : Object
      {
         if(data == null || getQualifiedClassName(data) != "Object") throw new Error("INVALID_PROFILE");
         var nickname:String = data.name is String ? String(data.name).replace(/[\x00-\x1f\x7f]/g,"").replace(/^\s+|\s+$/g,"") : "Player";
         if(nickname.length == 0) nickname = "Player";
         if(nickname.length > 32) nickname = nickname.substr(0,32);
         var result:Object = {"name":nickname,"gender":data.gender === true,"level":1,"experience":0};
         result.language = data.language is String && ["en","ru","fr","es","vi","ti","zh"].indexOf(data.language) >= 0 ? String(data.language) : "en";
         var defaults:Object = {"hair":1,"head":1,"hair_color":0};
         for each(var key:String in ["hair","head","hair_color"])
         {
            if(data[key] === undefined || data[key] === null) result[key] = defaults[key];
            else
            {
               if(!validInteger(data[key],0,4)) throw new Error("INVALID_APPEARANCE");
               result[key] = int(data[key]);
            }
         }
         var inventory:Object;
         if(imported && data.another_data != null && data.another_data.items != null)
         {
            inventory = safeInventory(data.another_data);
            if(!validInteger(data.level,Experience.MIN_LEVEL,Experience.MAX_LEVEL)) throw new Error("INVALID_LEVEL");
            result.level = int(data.level);
            result.experience = Experience.levelToExperience(result.level);
         }
         else
         {
            var empty:Array = [];
            for(var i:int = 0; i < 45; i++) empty.push(null);
            inventory = {"items":empty,"armors":[null,null,null],"social_armors":[null,null,null],"projectiles":[null,null,null]};
         }
         inventory.item_in_hand = 0;
         inventory.health = 100;
         inventory.experience_version = 1;
         inventory.completed = false;
         inventory.cur_task = 0;
         inventory.timer_spent = 0;
         inventory.tasks = [];
         inventory.hints = [];
         inventory.achievs = {};
         inventory.quests = {"completed_quest_count":0,"all_quests_completed":false};
         inventory.rewards = [];
         for each(var stat:String in ["killed_mob_count","killed_unique_mob_count","killed_enemy_mob_count","killed_enemy_unique_mob_count","crafted_item_count","mined_item_count","placed_item_count","destroyed_item_count","mined_block_count","melted_ore_count","created_potion_count","grown_flower_count","placed_torch_count","crafted_metallic_item_count","melted_roast_count","ranged_killed_mob_count","grown_tree_count","gargoyle_killed_count","unique_big_spider_killed_count","unique_zombie_killed_count","unique_stone_golem_killed_count","opened_treasure_chests","crystal_life_found","saved_planet","reward_last_enterance_hours","reward_day_counter","shadow_mosquiton_killed_count","shadow_tyrant_killed_count","shadow_imperator_killed_count"])
            inventory[stat] = 0;
         for each(var flag:String in ["drank_first_potion","leather_helmet_crafted","leather_chainmail_crafted","leather_greaves_crafted","iron_helmet_crafted","iron_chainmail_crafted","iron_greaves_crafted","iron_sword_crafted","iron_pickaxe_crafted","healing_potion_crafted","antidote_potion_crafted","notificationFirstNight"])
            inventory[flag] = false;
         inventory.crystal_life_indices = [];
         result.another_data = inventory;
         result.warehouse_data = null;
         return result;
      }

      public function applyProfile(param1:Object) : void
      {
         param1 = safeProfile(param1,true);
         if(param1.name != null)
         {
            name = String(param1.name);
         }
         if(param1.gender !== undefined)
         {
            gender = Boolean(param1.gender);
         }
         if(param1.hair !== undefined)
         {
            hairIndex = int(param1.hair);
         }
         if(param1.head !== undefined)
         {
            headIndex = int(param1.head);
         }
         if(param1.hair_color !== undefined)
         {
            hairColorIndex = int(param1.hair_color);
         }
         if(param1.level !== undefined)
         {
            level = int(param1.level);
         }
         if(param1.another_data != null)
         {
            if(param1.another_data.items != null)
            {
               inventory.load(param1.another_data);
            }
            if(param1.another_data.item_in_hand !== undefined)
            {
               inventory.itemInHandIndex = int(param1.another_data.item_in_hand);
            }
            if(param1.another_data.health !== undefined)
            {
               health = int(param1.another_data.health);
            }
         }
         initHairAndHeadTextures();
      }

      public function setInputState(param1:int, param2:Number, param3:Number, param4:int) : void
      {
         if((param1 & ~31) != 0 || !isFinite(param2) || !isFinite(param3) || Math.abs(param2) > 360 || Math.abs(param3) > 360 || param4 < 0 || param4 >= CharacterInventory.ITEMS_COUNT) throw new Error("INVALID_PLAYER_INPUT");
         this._inputFlags = param1;
         networkHeadDegrees = param2;
         networkArmDegrees = param3;
         if(inventory != null)
         {
            inventory.itemInHandIndex = param4;
         }
      }

      public function setReplicaState(param1:Number, param2:Number, param3:Number, param4:Number, param5:int, param6:int, param7:int, param8:Number, param9:Number, param10:int, param11:Boolean, param12:int) : void
      {
         if(!isFinite(param1) || !isFinite(param2) || !isFinite(param3) || !isFinite(param4) || !isFinite(param8) || !isFinite(param9) || Math.abs(param1) > 1000000000 || Math.abs(param2) > 1000000000 || Math.abs(param3) > 10000 || Math.abs(param4) > 10000 || (param5 != -1 && param5 != 1) || param6 < 0 || param6 > 255 || param7 < 0 || param7 > 255 || Math.abs(param8) > 360 || Math.abs(param9) > 360 || param10 < 0 || param10 > 10000000 || param12 < 0 || param12 >= CharacterInventory.ITEMS_COUNT) throw new Error("INVALID_REPLICA_STATE");
         this._targetX = param1;
         this._targetY = param2;
         this._targetVX = param3;
         this._targetVY = param4;
         this._hasTarget = true;
         direction = param5;
         bodyFrame = param6;
         handFrame = param7;
         networkHeadDegrees = param8;
         networkArmDegrees = param9;
         health = param10;
         alive = param11;
         if(inventory != null)
         {
            inventory.itemInHandIndex = param12;
         }
      }

      public function resetAt(param1:Number, param2:Number) : void
      {
         reset();
         setPosition(param1,param2);
         this._targetX = param1;
         this._targetY = param2;
         this._hasTarget = true;
         respawnTimer = 0;
      }

      override public function creatureAttacking(param1:int, param2:CreatureEntity) : void
      {
         var _loc3_:Boolean = alive;
         super.creatureAttacking(param1,param2);
         if(Context.multiplayer != null)
         {
            Context.multiplayer["onPlayerDamagedByPlayer"](this,param2,_loc3_);
         }
      }

      override public function projectileAttacking(param1:int, param2:ProjectileEntity) : void
      {
         var _loc3_:Boolean = alive;
         super.projectileAttacking(param1,param2);
         if(Context.multiplayer != null)
         {
            Context.multiplayer["onPlayerDamagedByPlayer"](this,param2 == null ? null : param2.owner,_loc3_);
         }
      }

      override public function update(param1:int) : void
      {
         if(networkReplica)
         {
            this.updateReplica(param1);
            return;
         }
         this.upControl = (this._inputFlags & 1) != 0;
         this.downControl = (this._inputFlags & 2) != 0;
         this.leftControl = (this._inputFlags & 4) != 0;
         this.rightControl = (this._inputFlags & 8) != 0;
         this.jumpControl = (this._inputFlags & 0x10) != 0;
         super.update(param1);
      }

      private function updateReplica(param1:int) : void
      {
         if(!this._hasTarget)
         {
            return;
         }
         var _loc2_:Number = Math.min(1,param1 / 80);
         position.x += (this._targetX - position.x) * _loc2_;
         position.y += (this._targetY - position.y) * _loc2_;
         velocity.x = this._targetVX;
         velocity.y = this._targetVY;
         renderPosition.x = Math.round(position.x);
         renderPosition.y = Math.round(position.y);
         center.x = position.x + width * 0.5;
         center.y = position.y + height * 0.5;
         updateBuffsEffects(param1);
         if(inventory != null)
         {
            if(this.currentItemStack != this.inventory.items[this.inventory.itemInHandIndex])
            {
               this.itemInHand = null;
               this.currentItemStack = this.inventory.items[this.inventory.itemInHandIndex];
               if(this.activeItemInHand != null)
               {
                  this.activeItemInHand.removed();
                  this.activeItemInHand = null;
               }
               if(this.currentItemStack != null)
               {
                  this.itemInHand = this.currentItemStack.item;
                  if(this.itemInHand.activeItem != null)
                  {
                     this.activeItemInHand = new this.itemInHand.activeItem(this,this.currentItemStack);
                     this.activeItemInHand.added();
                  }
               }
            }
         }
         if(this.activeItemInHand != null)
         {
            this.activeItemInHand.update(param1);
         }
      }
   }
}
