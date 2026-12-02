# Retire campaign messages/missions without breaking old event script calls or
# deleting save fields. The Phone remains a dependency of the other menus.
module NordelunaPhone
  remove_const(:VERSION)
  VERSION = '1.7.1'
  RETIRED_APPS = [:messages, :missions].freeze
  HOME_ORDER.reject! { |key| RETIRED_APPS.include?(key) }

  module RemovedApps
    def messages; []; end
    def missions; []; end
    def open_messages; false; end
    def open_missions; false; end
    def send_message(*args); false; end
    def add_mission(*args); false; end
    def complete_mission(*args); false; end
    def set_mission_progress(*args); false; end
    def notifications
      super.reject { |key,_| RETIRED_APPS.include?(key) }
    end
    def notification_count(key)
      RETIRED_APPS.include?(key) ? 0 : super
    end
    def notify(key,*args)
      return false if RETIRED_APPS.include?(key)
      super
    end
  end
  singleton_class.prepend(RemovedApps)
end
NordelunaPhone::RETIRED_APPS.each { |key| MenuHandlers.remove(:pause_menu,key) }
